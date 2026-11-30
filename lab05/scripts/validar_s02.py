"""Valida a completude, a consistência e o formato dos dados da coleta S02.

Adapta a validação para a S02 (#174):
- Aceita respostas HTTP 200 e HTTP 5xx (500–599) como linhas válidas para M3;
- Suporta validação da coleta warm (amostra_s02.csv) e da coleta cold separada
  (amostra_s02_cold.csv);
- Confere o resumo estatístico e a integridade dos relatórios axe-core (8 relatórios:
  2 versões × 4 telas, incluindo tentativa_quiz).

Uso::

    python scripts/validar_s02.py [--dir dados/reais] [--repeticoes 80] [--repeticoes-cold 10]

Sai com código 0 quando não há problemas e 1 caso contrário (uma linha por problema).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from coleta_piloto import (
    COLUNAS_CSV,
    VERSOES,
    calcular_resumo_estatistico,
)
from coleta_s02 import (
    DIR_DADOS_S02,
    NOME_CSV_COLD,
    NOME_CSV_S02,
    NOME_JSON_COLD,
    NOME_JSON_S02,
    TELAS_S02,
)
from validar_piloto import (
    TOLERANCIA_RESUMO,
    ler_csv,
    tipar_linha,
    validar_axe,
    validar_meta,
    validar_resumo,
)

STATUS_HTTP_VALIDOS = {200, *range(500, 600)}


def validar_amostras_s02(
    colunas: list[str],
    linhas: list[dict[str, str]],
    repeticoes: int = 80,
    telas: tuple[tuple[str, str], ...] = TELAS_S02,
    cache_esperado: str | None = "warm",
) -> list[str]:
    """Retorna lista de problemas encontrados no CSV da S02."""
    problemas: list[str] = []

    if colunas != list(COLUNAS_CSV):
        problemas.append(f"colunas inesperadas: {colunas} (esperado {list(COLUNAS_CSV)})")
        return problemas

    esperado = repeticoes * len(telas) * len(VERSOES)
    if len(linhas) != esperado:
        problemas.append(f"{len(linhas)} linhas (esperado {esperado})")

    telas_validas = {nome for nome, _ in telas}
    rotas_por_tela: dict[str, set[str]] = {}
    contagem: dict[tuple[str, str], int] = {}
    ordens_por_tela: dict[str, dict[tuple[str, str], int]] = {}
    primeiro_do_par: tuple[int, dict[str, Any]] | None = None

    for numero, bruta in enumerate(linhas, start=2):
        try:
            linha = tipar_linha(bruta)
        except (TypeError, ValueError, KeyError) as erro:
            problemas.append(f"linha {numero}: valor não numérico ou ausente ({erro})")
            primeiro_do_par = None
            continue

        if linha["id"] != numero - 1:
            problemas.append(f"linha {numero}: id {linha['id']} fora de sequência")
        if linha["versao"] not in VERSOES:
            problemas.append(f"linha {numero}: versão desconhecida {linha['versao']!r}")
        if linha["tela"] not in telas_validas:
            problemas.append(f"linha {numero}: tela desconhecida {linha['tela']!r}")

        # Validação de status HTTP da S02 (#174: 200 ou 5xx para M3)
        if linha["status_http"] not in STATUS_HTTP_VALIDOS:
            problemas.append(
                f"linha {numero}: status_http {linha['status_http']} inválido (deve ser 200 ou 5xx)"
            )

        if linha["ttfb_ms"] <= 0:
            problemas.append(f"linha {numero}: ttfb_ms não positivo")
        if linha["ttfb_ms"] > linha["tempo_total_ms"]:
            problemas.append(f"linha {numero}: ttfb_ms maior que tempo_total_ms")

        # Em timeouts/erros (504/5xx), tamanho_bytes pode ser 0
        if linha["status_http"] == 200 and linha["tamanho_bytes"] <= 0:
            problemas.append(f"linha {numero}: tamanho_bytes não positivo em status 200")
        elif linha["tamanho_bytes"] < 0:
            problemas.append(f"linha {numero}: tamanho_bytes negativo")

        if not 1 <= linha["repeticao"] <= repeticoes:
            problemas.append(f"linha {numero}: repeticao {linha['repeticao']} fora de 1..{repeticoes}")

        if cache_esperado and linha["cache"] != cache_esperado:
            problemas.append(
                f"linha {numero}: cache {linha['cache']!r} (esperado {cache_esperado!r})"
            )

        # Verificação do par contrabalanceado ABBA
        if (numero - 2) % 2 == 0:
            primeiro_do_par = (numero, linha)
        elif primeiro_do_par is not None:
            num_primeiro, primeiro = primeiro_do_par
            primeiro_do_par = None
            if (primeiro["repeticao"], primeiro["tela"]) != (linha["repeticao"], linha["tela"]):
                problemas.append(
                    f"linhas {num_primeiro}-{numero}: par com repeticao/tela divergentes "
                    f"({primeiro['repeticao']}/{primeiro['tela']} e "
                    f"{linha['repeticao']}/{linha['tela']})"
                )
            elif primeiro["versao"] == linha["versao"]:
                problemas.append(
                    f"linhas {num_primeiro}-{numero}: versão repetida no par ({linha['versao']})"
                )
            elif primeiro["versao"] in VERSOES and linha["versao"] in VERSOES:
                contagem_tela = ordens_por_tela.setdefault(linha["tela"], {})
                par = (primeiro["versao"], linha["versao"])
                contagem_tela[par] = contagem_tela.get(par, 0) + 1

        rotas_por_tela.setdefault(linha["tela"], set()).add(linha["rota"])
        chave = (linha["versao"], linha["tela"])
        contagem[chave] = contagem.get(chave, 0) + 1

    for tela, rotas in rotas_por_tela.items():
        if len(rotas) > 1:
            problemas.append(f"{tela}: rotas diferentes entre linhas ({sorted(rotas)})")

    for versao in VERSOES:
        for tela, _ in telas:
            n = contagem.get((versao, tela), 0)
            if n != repeticoes:
                problemas.append(f"{versao}/{tela}: {n} amostras (esperado {repeticoes})")

    if repeticoes >= 2:
        ordem_ab = VERSOES
        ordem_ba = tuple(reversed(VERSOES))
        for tela, _ in telas:
            contagem_tela = ordens_por_tela.get(tela, {})
            n_ab = contagem_tela.get(ordem_ab, 0)
            n_ba = contagem_tela.get(ordem_ba, 0)
            if abs(n_ab - n_ba) > 1:
                problemas.append(
                    f"{tela}: ordem dos pares desbalanceada "
                    f"({n_ab}× {ordem_ab[0]}->{ordem_ab[1]}, "
                    f"{n_ba}× {ordem_ba[0]}->{ordem_ba[1]})"
                )

    return problemas


def validar_diretorio_s02(
    diretorio: Path,
    repeticoes: int = 80,
    exigir_real: bool = True,
    telas: tuple[tuple[str, str], ...] = TELAS_S02,
    repeticoes_cold: int | None = None,
) -> list[str]:
    """Valida CSV, resumo e relatórios axe da coleta S02 (warm e cold se presente)."""
    caminho_csv = diretorio / NOME_CSV_S02
    caminho_json = diretorio / NOME_JSON_S02
    for caminho in (caminho_csv, caminho_json):
        if not caminho.is_file():
            return [f"arquivo ausente: {caminho}"]

    colunas, linhas = ler_csv(caminho_csv)
    problemas = validar_amostras_s02(
        colunas, linhas, repeticoes=repeticoes, telas=telas, cache_esperado="warm"
    )
    if problemas:
        return problemas

    try:
        with open(caminho_json, encoding="utf-8") as f:
            resumo = json.load(f)
    except json.JSONDecodeError as erro:
        return [f"{caminho_json.name} não é JSON válido ({erro})"]

    problemas += validar_resumo(
        [tipar_linha(bruta) for bruta in linhas], resumo, telas=telas
    )

    if exigir_real:
        problemas += validar_meta(resumo)
        problemas += validar_axe(diretorio / "axe", telas=telas)

    # Validação da coleta cold (se arquivo cold existir ou se repeticoes_cold foi especificado)
    caminho_cold_csv = diretorio / NOME_CSV_COLD
    caminho_cold_json = diretorio / NOME_JSON_COLD

    if caminho_cold_csv.is_file():
        colunas_c, linhas_c = ler_csv(caminho_cold_csv)
        # Se não informado, deduz do total de linhas: N_cold = total / (len(telas) * len(VERSOES))
        n_cold = repeticoes_cold or (len(linhas_c) // (len(telas) * len(VERSOES)))
        problemas_cold = validar_amostras_s02(
            colunas_c, linhas_c, repeticoes=n_cold, telas=telas, cache_esperado="cold"
        )
        problemas += problemas_cold
        if caminho_cold_json.is_file() and not problemas_cold:
            try:
                with open(caminho_cold_json, encoding="utf-8") as f:
                    resumo_c = json.load(f)
                problemas += validar_resumo(
                    [tipar_linha(bruta) for bruta in linhas_c], resumo_c, telas=telas
                )
            except json.JSONDecodeError as erro:
                problemas.append(f"{caminho_cold_json.name} não é JSON válido ({erro})")

    return problemas


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Valida os dados da coleta S02")
    parser.add_argument("--dir", type=Path, default=DIR_DADOS_S02)
    parser.add_argument("--repeticoes", type=int, default=80)
    parser.add_argument("--repeticoes-cold", type=int, default=None)
    parser.add_argument(
        "--permitir-simulado",
        action="store_true",
        help="Aceita dados simulados (sem meta.origem real nem relatórios axe)",
    )
    args = parser.parse_args(argv)

    problemas = validar_diretorio_s02(
        diretorio=args.dir,
        repeticoes=args.repeticoes,
        exigir_real=not args.permitir_simulado,
        telas=TELAS_S02,
        repeticoes_cold=args.repeticoes_cold,
    )
    if problemas:
        print(f"{len(problemas)} problema(s) em {args.dir}:", file=sys.stderr)
        for problema in problemas:
            print(f"- {problema}", file=sys.stderr)
        return 1
    print(f"OK: dados S02 de {args.dir} completos, consistentes e no formato esperado.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
