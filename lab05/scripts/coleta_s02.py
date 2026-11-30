"""Coleta da Sprint Lab05S02 (TTFB e M3) para Moodle 4.5 LTS vs 5.3 LTS.

Implementação do runner definitivo da S02 (#174):
- Mede as 4 telas da S02 (``login``, ``dashboard``, ``curso`` e ``tentativa_quiz`` em
  ``/mod/quiz/attempt.php``), com ordem contrabalanceada ABBA determinística;
- Para ``tentativa_quiz``, inicia a tentativa via POST em ``startattempt.php``,
  mede o GET em ``attempt.php`` e descarta no ``finally`` via CLI
  (``quiz_delete_attempt``) sem acumular dados no banco;
- Registra respostas HTTP 5xx e timeouts como linhas de erro válidas para M3, em
  vez de abortar a coleta;
- Trata o problema P12 (recusa intermitente de login) com retentativas e probe;
- Executa coleta ``warm`` (N = 80 repetições por tela e versão, 640 requisições) e
  coleta ``cold`` separada (purga de cache entre repetições).
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import random
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable
from urllib.parse import parse_qs, urlparse

import httpx
import numpy as np

from coleta_piloto import (
    COLUNAS_CSV,
    RAIZ_LAB05,
    SERVICOS,
    TELAS_PUBLICAS,
    TIMEOUT_S,
    VERSOES,
    ErroColeta,
    _compose_exec,
    adicionar_args_alvo,
    coletar_amostras,
    ordem_versoes_par,
    purgar_cache,
    salvar_dados_piloto,
)

DIR_DADOS_S02 = RAIZ_LAB05 / "dados" / "reais"
DIR_DADOS_S02_SIMULADO = RAIZ_LAB05 / "dados" / "reais_simulado"

NOME_CSV_S02 = "amostra_s02.csv"
NOME_JSON_S02 = "resumo_s02.json"
NOME_CSV_COLD = "amostra_s02_cold.csv"
NOME_JSON_COLD = "resumo_s02_cold.json"

TELAS_S02 = (
    ("login", "/login/index.php"),
    ("dashboard", "/my/"),
    ("curso", "/course/view.php?id=2"),
    ("tentativa_quiz", "/mod/quiz/attempt.php?cmid=6"),
)

CALIBRACAO_SIMULADA_S02 = {
    "4.5_lts": {
        "login": (14.32, 0.23),
        "dashboard": (62.31, 0.15),
        "curso": (51.23, 0.18),
        "tentativa_quiz": (78.50, 0.22),
    },
    "5.3_lts": {
        "login": (16.09, 0.20),
        "dashboard": (63.37, 0.25),
        "curso": (54.98, 0.16),
        "tentativa_quiz": (84.10, 0.20),
    },
}

_PHP_DESCARTAR_TENTATIVA = (
    "define('CLI_SCRIPT', true);"
    "require '/var/www/html/config.php';"
    "require_once $CFG->dirroot . '/mod/quiz/locallib.php';"
    "$aid = (int) $argv[1];"
    "if ($att = $DB->get_record('quiz_attempts', ['id' => $aid])) {"
    "  $quiz = $DB->get_record('quiz', ['id' => $att->quiz], '*', MUST_EXIST);"
    "  $tx = $DB->start_delegated_transaction();"
    "  quiz_delete_attempt($att, $quiz);"
    "  $tx->allow_commit();"
    "}"
)


def extrair_cmid(rota_quiz: str) -> int:
    """Extrai o ``cmid`` numérico de uma rota como ``/mod/quiz/view.php?id=6``."""
    achado = re.search(r"[?&](?:cmid|id)=(\d+)", rota_quiz)
    if not achado:
        raise ErroColeta(f"Não foi possível extrair cmid de {rota_quiz!r}")
    return int(achado.group(1))


def extrair_sesskey(cliente: httpx.Client, cmid: int) -> str:
    """Obtém o ``sesskey`` da sessão autenticada a partir da página do quiz."""
    resposta = cliente.get(f"/mod/quiz/view.php?id={cmid}")
    if resposta.status_code != 200:
        raise ErroColeta(f"Falha ao abrir quiz cmid={cmid}: status {resposta.status_code}")
    for padrao in (
        r'"sesskey"\s*:\s*"([^"]+)"',
        r'name="sesskey"\s+value="([^"]+)"',
        r"sesskey=([A-Za-z0-9]+)",
    ):
        achado = re.search(padrao, resposta.text)
        if achado:
            return achado.group(1)
    raise ErroColeta(f"sesskey não encontrado ao abrir /mod/quiz/view.php?id={cmid}")


def extrair_attempt_id(url: str) -> int:
    """Extrai o parâmetro ``attempt`` de uma URL ``/mod/quiz/attempt.php?...``."""
    query = parse_qs(urlparse(url).query)
    valores = query.get("attempt")
    if not valores or not valores[0].isdigit():
        raise ErroColeta(f"Parâmetro attempt ausente em {url!r}")
    return int(valores[0])


def iniciar_tentativa_quiz(cliente: httpx.Client, cmid: int, sesskey: str) -> int:
    """Inicia uma tentativa via ``POST /mod/quiz/startattempt.php`` sem seguir redirect."""
    resposta = cliente.post(
        "/mod/quiz/startattempt.php",
        data={"cmid": str(cmid), "sesskey": sesskey},
        follow_redirects=False,
    )
    if resposta.status_code not in (302, 303) or "location" not in resposta.headers:
        raise ErroColeta(
            f"startattempt.php não redirecionou (status {resposta.status_code})"
        )
    return extrair_attempt_id(resposta.headers["location"])


def descartar_tentativa_quiz(servico: str, attempt_id: int) -> None:
    """Remove a tentativa do banco via ``quiz_delete_attempt`` dentro do contêiner."""
    _compose_exec(
        servico,
        "php",
        "-r",
        _PHP_DESCARTAR_TENTATIVA,
        "--",
        str(attempt_id),
        check=True,
    )


# --------------------------------------------------------------------------- #
# Tratamento de P12 (recusa intermitente de login)
# --------------------------------------------------------------------------- #


def autenticar_com_retry_s02(
    cliente: httpx.Client,
    usuario: str,
    senha: str,
    max_tentativas: int = 3,
    pausa_backoff_s: float = 0.5,
    probe: bool = True,
) -> None:
    """Autentica o estudante com retentativas contra o problema P12 e probe pós-login."""
    ultimo_erro = None
    for tentativa in range(1, max_tentativas + 1):
        try:
            pagina = cliente.get("/login/index.php")
            achado = re.search(r'name="logintoken"\s+value="([^"]+)"', pagina.text)
            dados = {"username": usuario, "password": senha}
            if achado:
                dados["logintoken"] = achado.group(1)
            resposta = cliente.post("/login/index.php", data=dados)
            if "/login/" in str(resposta.url) or "loginerrormessage" in resposta.text:
                raise ErroColeta(f"Falha de autenticação do usuário {usuario!r} (tentativa {tentativa}/{max_tentativas})")

            # Probe confirmatório da sessão
            if probe:
                verificacao = cliente.get("/my/")
                if verificacao.status_code != 200 or "/login/" in str(verificacao.url):
                    raise ErroColeta(f"Probe de sessão falhou para {usuario!r} (tentativa {tentativa}/{max_tentativas})")
            return
        except ErroColeta as err:
            ultimo_erro = err
            if tentativa < max_tentativas:
                time.sleep(pausa_backoff_s * tentativa)
                cliente.cookies.clear()

    raise ultimo_erro or ErroColeta(f"Não foi possível autenticar {usuario!r}")


# --------------------------------------------------------------------------- #
# Medição HTTP com suporte a 5xx e Timeout (M3)
# --------------------------------------------------------------------------- #


def medir_requisicao_s02(
    cliente: httpx.Client,
    rota: str,
    timeout_s: float = TIMEOUT_S,
) -> dict[str, Any]:
    """Mede requisição registrando 5xx e timeouts como erros válidos para M3."""
    inicio = time.perf_counter()
    try:
        with cliente.stream("GET", rota) as resposta:
            ttfb = time.perf_counter() - inicio
            corpo = resposta.read()
            total = time.perf_counter() - inicio
            status = resposta.status_code
            return {
                "status_http": status,
                "ttfb_ms": round(ttfb * 1000, 2),
                "tempo_total_ms": round(total * 1000, 2),
                "tamanho_bytes": len(corpo),
            }
    except (httpx.TimeoutException, httpx.ReadTimeout, httpx.ConnectTimeout):
        decorrido = time.perf_counter() - inicio
        return {
            "status_http": 504,  # Gateway Timeout mapeado para M3
            "ttfb_ms": round(decorrido * 1000, 2),
            "tempo_total_ms": round(decorrido * 1000, 2),
            "tamanho_bytes": 0,
        }


# --------------------------------------------------------------------------- #
# Coleta S02 Real
# --------------------------------------------------------------------------- #


def coletar_amostras_s02(
    clientes: dict[str, httpx.Client],
    clientes_publicos: dict[str, httpx.Client],
    telas: tuple[tuple[str, str], ...] = TELAS_S02,
    n_repeticoes: int = 80,
    pausa_ms: tuple[int, int] = (200, 500),
    semente: int = 42,
    dormir: Callable[[float], None] | None = None,
    descartar_tentativa: Callable[[str, int], None] | None = None,
    medidor: Callable[[httpx.Client, str], dict[str, Any]] | None = None,
    rotulo_cache: str = "warm",
) -> list[dict[str, Any]]:
    """Mede as telas da S02 nas duas versões com ordem ABBA contrabalanceada.

    Registra status 200 e erros 5xx/timeout para M3 sem abortar a coleta.
    Descarta a tentativa de quiz em bloco ``finally`` para manter o banco limpo.
    """
    dormir = dormir or time.sleep
    descartar = descartar_tentativa or descartar_tentativa_quiz
    medir_req = medidor or medir_requisicao_s02
    gerador = random.Random(semente)
    sesskeys: dict[str, str] = {}

    def medir(versao: str, tela: str, rota: str, _repeticao: int) -> dict[str, Any]:
        if tela == "tentativa_quiz":
            cmid = extrair_cmid(rota)
            cliente = clientes[versao]
            if versao not in sesskeys:
                sesskeys[versao] = extrair_sesskey(cliente, cmid)
            attempt_id = iniciar_tentativa_quiz(cliente, cmid, sesskeys[versao])
            try:
                medida = medir_req(
                    cliente, f"/mod/quiz/attempt.php?attempt={attempt_id}&cmid={cmid}"
                )
            finally:
                descartar(SERVICOS[versao], attempt_id)
        else:
            cliente = (clientes_publicos if tela in TELAS_PUBLICAS else clientes)[versao]
            medida = medir_req(cliente, rota)

        status = medida["status_http"]
        # Status 200 e erros de servidor 5xx/timeouts são aceitos para alimentar M3
        if status != 200 and not (500 <= status <= 599):
            raise ErroColeta(f"{versao} {tela} {rota}: status inesperado {status}")

        dormir(gerador.uniform(*pausa_ms) / 1000)
        return medida

    amostras = coletar_amostras(medir, telas, n_repeticoes)
    # Ajusta o marcador de cache conforme solicitado (warm para principal, cold para separada)
    for a in amostras:
        a["cache"] = rotulo_cache
    return amostras


def coletar_amostras_s02_cold(
    clientes: dict[str, httpx.Client],
    clientes_publicos: dict[str, httpx.Client],
    telas: tuple[tuple[str, str], ...] = TELAS_S02,
    n_repeticoes: int = 10,
    pausa_ms: tuple[int, int] = (200, 500),
    semente: int = 42,
    purgador: Callable[[str], None] | None = None,
    dormir: Callable[[float], None] | None = None,
    descartar_tentativa: Callable[[str, int], None] | None = None,
    medidor: Callable[[httpx.Client, str], dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Executa a coleta cold separada purgando os caches antes de cada requisição."""
    purga = purgador or (lambda v: purgar_cache(SERVICOS[v]))
    dormir = dormir or time.sleep
    descartar = descartar_tentativa or descartar_tentativa_quiz
    medir_req = medidor or medir_requisicao_s02
    gerador = random.Random(semente)
    sesskeys: dict[str, str] = {}
    amostras: list[dict[str, Any]] = []

    for repeticao in range(1, n_repeticoes + 1):
        for indice_tela, (tela, rota) in enumerate(telas):
            for versao in ordem_versoes_par(repeticao, indice_tela):
                # Purga o cache da versão antes da requisição cold
                purga(versao)

                if tela == "tentativa_quiz":
                    cmid = extrair_cmid(rota)
                    cliente = clientes[versao]
                    if versao not in sesskeys:
                        sesskeys[versao] = extrair_sesskey(cliente, cmid)
                    attempt_id = iniciar_tentativa_quiz(cliente, cmid, sesskeys[versao])
                    try:
                        medida = medir_req(
                            cliente, f"/mod/quiz/attempt.php?attempt={attempt_id}&cmid={cmid}"
                        )
                    finally:
                        descartar(SERVICOS[versao], attempt_id)
                else:
                    cliente = (clientes_publicos if tela in TELAS_PUBLICAS else clientes)[versao]
                    medida = medir_req(cliente, rota)

                status = medida["status_http"]
                if status != 200 and not (500 <= status <= 599):
                    raise ErroColeta(f"{versao} {tela} {rota}: status inesperado {status}")

                amostras.append(
                    {
                        "id": len(amostras) + 1,
                        "versao": versao,
                        "tela": tela,
                        "rota": rota,
                        "repeticao": repeticao,
                        "cache": "cold",
                        **medida,
                    }
                )
                dormir(gerador.uniform(*pausa_ms) / 1000)

    return amostras


# --------------------------------------------------------------------------- #
# Modo simulado S02
# --------------------------------------------------------------------------- #


def coletar_amostras_simuladas_s02(
    n_repeticoes: int = 80,
    semente: int = 42,
    taxa_erro_5xx: float = 0.0,
    rotulo_cache: str = "warm",
) -> list[dict[str, Any]]:
    """Gera amostras sintéticas da S02, opcionalmente injetando erros 5xx/timeout para M3."""
    rng = np.random.default_rng(semente)
    telas = TELAS_S02
    tabela = CALIBRACAO_SIMULADA_S02
    amostras: list[dict[str, Any]] = []

    for repeticao in range(1, n_repeticoes + 1):
        for indice_tela, (tela, rota) in enumerate(telas):
            for versao in ordem_versoes_par(repeticao, indice_tela):
                # Simula eventual erro 5xx para teste de M3
                if taxa_erro_5xx > 0.0 and rng.random() < taxa_erro_5xx:
                    status = 500 if rng.random() < 0.5 else 504
                    ttfb = 60000.0 if status == 504 else float(rng.uniform(100.0, 500.0))
                    total = ttfb
                    tam = 0
                else:
                    status = 200
                    mediana_base, sigma = tabela[versao][tela]
                    fator_frio = float(rng.uniform(1.8, 3.2)) if rotulo_cache == "cold" else 1.0
                    ttfb = float(rng.lognormal(mean=np.log(mediana_base * fator_frio), sigma=sigma))
                    total = ttfb + float(rng.uniform(15.0, 45.0))
                    tam = 42100 if tela in ("curso", "tentativa_quiz") else 18450

                amostras.append(
                    {
                        "id": len(amostras) + 1,
                        "versao": versao,
                        "tela": tela,
                        "rota": rota,
                        "repeticao": repeticao,
                        "cache": rotulo_cache,
                        "status_http": status,
                        "ttfb_ms": round(ttfb, 2),
                        "tempo_total_ms": round(total, 2),
                        "tamanho_bytes": tam,
                    }
                )

    return amostras


def coletar_amostras_simuladas_s02_cold(
    n_repeticoes: int = 10,
    semente: int = 43,
) -> list[dict[str, Any]]:
    """Gera amostras sintéticas da coleta cold separada."""
    return coletar_amostras_simuladas_s02(
        n_repeticoes=n_repeticoes,
        semente=semente,
        rotulo_cache="cold",
    )


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #


def resolver_alvo_s02(
    args: argparse.Namespace,
) -> tuple[dict[str, str], tuple[tuple[str, str], ...]]:
    """Devolve URLs por versão e telas S02 com as rotas informadas nas flags."""
    cmid = extrair_cmid(args.rota_quiz)
    sobrescritas = {
        "curso": args.rota_curso,
        "tentativa_quiz": f"/mod/quiz/attempt.php?cmid={cmid}",
    }
    telas = tuple((nome, sobrescritas.get(nome, rota)) for nome, rota in TELAS_S02)
    urls = {"4.5_lts": args.url_4_5, "5.3_lts": args.url_5_3}
    return urls, telas


def construir_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Coleta S02 Lab05 - Moodle (Warm e Cold)")
    parser.add_argument(
        "--repeticoes",
        type=int,
        default=80,
        help="Número de repetições warm por tela e versão (default: 80)",
    )
    parser.add_argument(
        "--repeticoes-cold",
        type=int,
        default=10,
        help="Número de repetições cold separadas por tela e versão (default: 10)",
    )
    parser.add_argument(
        "--pular-cold",
        action="store_true",
        help="Não executa a coleta cold separada",
    )
    parser.add_argument(
        "--simulado",
        action="store_true",
        help="Gera dados sintéticos em dados/reais_simulado/ (não são medições)",
    )
    adicionar_args_alvo(parser)
    parser.add_argument(
        "--sem-purga",
        action="store_true",
        help="Não purga o cache antes do início da coleta warm",
    )
    parser.add_argument(
        "--saida",
        type=Path,
        default=None,
        help="Diretório de saída (default: dados/reais, ou dados/reais_simulado)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = construir_parser().parse_args(argv)

    if args.simulado:
        destino = args.saida or DIR_DADOS_S02_SIMULADO
        print(f"[SIMULADO S02] {args.repeticoes} repetições warm por tela (dados sintéticos)...")
        amostras_warm = coletar_amostras_simuladas_s02(n_repeticoes=args.repeticoes)
        meta_warm = {
            "origem": "simulado",
            "coleta": "warm_s02",
            "ordem_pares": "contrabalanceada_abba",
            "gerado_em": datetime.now(timezone.utc).isoformat(),
        }
        salvar_dados_piloto(
            amostras_warm,
            destino,
            meta_warm,
            telas=TELAS_S02,
            nome_csv=NOME_CSV_S02,
            nome_json=NOME_JSON_S02,
        )

        if not args.pular_cold:
            print(f"[SIMULADO S02] {args.repeticoes_cold} repetições cold por tela...")
            amostras_cold = coletar_amostras_simuladas_s02_cold(n_repeticoes=args.repeticoes_cold)
            meta_cold = {
                "origem": "simulado",
                "coleta": "cold_s02",
                "ordem_pares": "contrabalanceada_abba",
                "gerado_em": datetime.now(timezone.utc).isoformat(),
            }
            salvar_dados_piloto(
                amostras_cold,
                destino,
                meta_cold,
                telas=TELAS_S02,
                nome_csv=NOME_CSV_COLD,
                nome_json=NOME_JSON_COLD,
            )
        print(f"Coleta simulada S02 concluída em {destino}.")
        return 0

    senha = os.environ.get("MOODLE_ALUNO_SENHA")
    if not senha:
        print("Defina MOODLE_ALUNO_SENHA (ver docker/.env.example).", file=sys.stderr)
        return 2

    destino = args.saida or DIR_DADOS_S02
    urls, telas = resolver_alvo_s02(args)

    def novo_cliente(versao: str) -> httpx.Client:
        return httpx.Client(
            base_url=urls[versao], follow_redirects=True, timeout=TIMEOUT_S
        )

    clientes = {v: novo_cliente(v) for v in VERSOES}
    publicos = {v: novo_cliente(v) for v in VERSOES}

    try:
        from coleta_piloto import ler_release_moodle

        releases = {v: ler_release_moodle(SERVICOS[v]) for v in VERSOES}

        # Autentica com retentativa contra o problema P12
        for cliente in clientes.values():
            autenticar_com_retry_s02(cliente, args.usuario, senha, probe=True)

        if not args.sem_purga:
            for versao in VERSOES:
                purgar_cache(SERVICOS[versao])

        print(f"Coletando S02 warm: {args.repeticoes} repetições por tela e versão...")
        amostras_warm = coletar_amostras_s02(
            clientes, publicos, telas, n_repeticoes=args.repeticoes, rotulo_cache="warm"
        )
        meta_warm = {
            "origem": "real",
            "releases_moodle": releases,
            "coleta": "warm_s02",
            "ordem_pares": "contrabalanceada_abba",
            "gerado_em": datetime.now(timezone.utc).isoformat(),
        }
        salvar_dados_piloto(
            amostras_warm,
            destino,
            meta_warm,
            telas=telas,
            nome_csv=NOME_CSV_S02,
            nome_json=NOME_JSON_S02,
        )

        if not args.pular_cold:
            print(f"Coletando S02 cold separada: {args.repeticoes_cold} repetições por tela...")
            amostras_cold = coletar_amostras_s02_cold(
                clientes, publicos, telas, n_repeticoes=args.repeticoes_cold
            )
            meta_cold = {
                "origem": "real",
                "releases_moodle": releases,
                "coleta": "cold_s02",
                "ordem_pares": "contrabalanceada_abba",
                "gerado_em": datetime.now(timezone.utc).isoformat(),
            }
            salvar_dados_piloto(
                amostras_cold,
                destino,
                meta_cold,
                telas=telas,
                nome_csv=NOME_CSV_COLD,
                nome_json=NOME_JSON_COLD,
            )

        print(f"Coleta S02 concluída em {destino}.")
        return 0
    except (ErroColeta, httpx.HTTPError, subprocess.CalledProcessError) as erro:
        print(f"Coleta S02 abortada: {erro}", file=sys.stderr)
        return 1
    finally:
        for cliente in (*clientes.values(), *publicos.values()):
            cliente.close()


if __name__ == "__main__":
    sys.exit(main())
