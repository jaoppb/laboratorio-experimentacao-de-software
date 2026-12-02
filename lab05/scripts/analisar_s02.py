"""Análise estatística completa da Sprint S02 (#175) para Moodle 4.5 LTS vs 5.3 LTS.

Implementa os cálculos planejados em ``docs/plano_analise.md`` (#165) e consolida a S02:
- M1 (TTFB) e M2 (Tempo Total): análise detalhada das repetições warm (N = 80) e cold (N = 10):
  - mediana, IQR, média, desvio-padrão, p50 e p95;
  - teste U de Mann-Whitney bicaudal com ajuste de Holm-Bonferroni entre as 4 telas;
  - tamanho de efeito Δ de Cliff com IC 95% bootstrap e razão entre medianas;
  - penalidade de cache (razão cold/warm) por tela e versão;
- M3 (Taxa de Erros HTTP):
  - proporção de respostas 5xx/timeout com IC 95% de Wilson;
  - comparação estatística via teste exato de Fisher (ou Z de duas proporções);
- M4 (Acessibilidade WCAG 2.1 AA via axe-core):
  - resolução do limite de poder do piloto via pareamento por regra WCAG (e regra × tela);
  - distribuição ordinal de violações por severidade (critical, serious, moderate, minor);
  - teste pareado de postos sinalizados de Wilcoxon sobre a unidade pareada definida.

Uso::

    python scripts/analisar_s02.py [--dir dados/reais] [--saida dados/reais/analise_s02.json] [--permitir-simulado]

Por padrão exige dados reais (`exigir_real=True`); use `--permitir-simulado` para
validação de pipeline com dados simulados. Grava ``lab05/dados/reais/analise_s02.json``
(ou ``<dir>/analise_s02.json``) e sai com código 0 em caso de sucesso.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any, Sequence

import numpy as np
import scipy
from scipy import stats

from analisar_piloto import (
    ALFA,
    NIVEL_IC,
    SEVERIDADES,
    VERSAO_BASE,
    VERSAO_NOVA,
    ajustar_holm,
    classificar_cliff,
    comparar_proporcoes,
    delta_cliff,
    ic_bootstrap_cliff,
    mann_whitney,
    p_minimo_wilcoxon,
    wilson,
)
from coleta_piloto import VERSOES
from coleta_s02 import (
    DIR_DADOS_S02,
    NOME_CSV_COLD,
    NOME_CSV_S02,
    NOME_JSON_COLD,
    NOME_JSON_S02,
    RAIZ_LAB05,
    TELAS_S02,
)
from validar_piloto import ler_csv, tipar_linha, validar_axe
from validar_s02 import validar_diretorio_s02

SEMENTE_S02 = 175
N_BOOTSTRAP_S02 = 10_000
ARQUIVO_SAIDA_S02 = "analise_s02.json"


# --------------------------------------------------------------------------- #
# Leitura e Descrição de Dados
# --------------------------------------------------------------------------- #


def ler_amostras_s02(caminho_csv: Path) -> list[dict[str, Any]]:
    """Lê e tipa as amostras do arquivo CSV informado."""
    _, linhas = ler_csv(caminho_csv)
    return [tipar_linha(linha) for linha in linhas]


def ler_axe_s02(diretorio: Path) -> dict[tuple[str, str], dict[str, Any]]:
    """Carrega os 8 relatórios axe-core da S02."""
    relatorios = {}
    for versao in VERSOES:
        for tela, _ in TELAS_S02:
            caminho = diretorio / "axe" / f"{versao}_{tela}.json"
            relatorios[(versao, tela)] = json.loads(caminho.read_text(encoding="utf-8"))
    return relatorios


def descrever_metricas(valores: Sequence[float]) -> dict[str, float | int]:
    """Calcula estatísticas descritivas completas: n, mediana, IQR, média, std, p50 e p95."""
    arr = np.asarray(valores, dtype=float)
    if arr.size == 0:
        return {
            "n": 0,
            "mediana_ms": 0.0,
            "iqr_ms": 0.0,
            "media_ms": 0.0,
            "desvio_padrao_ms": 0.0,
            "p50_ms": 0.0,
            "p95_ms": 0.0,
        }
    q1, q2, q3 = np.percentile(arr, [25, 50, 75])
    return {
        "n": int(arr.size),
        "mediana_ms": round(float(q2), 2),
        "iqr_ms": round(float(q3 - q1), 2),
        "media_ms": round(float(arr.mean()), 2),
        "desvio_padrao_ms": round(float(arr.std(ddof=1)), 2) if arr.size > 1 else 0.0,
        "p50_ms": round(float(q2), 2),
        "p95_ms": round(float(np.percentile(arr, 95)), 2),
    }


def extrair_serie(
    amostras: list[dict[str, Any]],
    versao: str,
    tela: str,
    coluna: str = "ttfb_ms",
) -> list[float]:
    """Filtra série numérica por versão e tela."""
    return [a[coluna] for a in amostras if a["versao"] == versao and a["tela"] == tela]


# --------------------------------------------------------------------------- #
# M1 (TTFB) e M2 (Tempo Total)
# --------------------------------------------------------------------------- #


def comparar_serie_desempenho(
    base: Sequence[float],
    nova: Sequence[float],
    rng: np.random.Generator,
    n_bootstrap: int = N_BOOTSTRAP_S02,
) -> dict[str, Any]:
    """Compara duas séries de desempenho com descritivas, razão, Mann-Whitney e Cliff's Δ."""
    desc_base = descrever_metricas(base)
    desc_nova = descrever_metricas(nova)
    med_base = desc_base["mediana_ms"]
    med_nova = desc_nova["mediana_ms"]
    razao = med_nova / med_base if med_base > 0 else 1.0
    d = delta_cliff(base, nova)
    ic_inf, ic_sup = ic_bootstrap_cliff(base, nova, rng, n_bootstrap=n_bootstrap)

    return {
        VERSAO_BASE: desc_base,
        VERSAO_NOVA: desc_nova,
        "razao_medianas": round(razao, 3),
        "variacao_percentual": round((razao - 1) * 100, 1),
        "mann_whitney": mann_whitney(base, nova),
        "delta_cliff": {
            "d": round(d, 3),
            "magnitude": classificar_cliff(d),
            "ic95": [round(ic_inf, 3), round(ic_sup, 3)],
        },
    }


def analisar_desempenho_s02(
    amostras_warm: list[dict[str, Any]],
    amostras_cold: list[dict[str, Any]] | None = None,
    semente: int = SEMENTE_S02,
    n_bootstrap: int = N_BOOTSTRAP_S02,
) -> dict[str, Any]:
    """Analisa M1 (TTFB) e M2 (Tempo Total) para warm e cold."""
    resultado_m1: dict[str, Any] = {}
    resultado_m2: dict[str, Any] = {}
    resultado_cold: dict[str, Any] = {}

    for indice, (tela, _) in enumerate(TELAS_S02):
        rng_m1 = np.random.default_rng([semente, indice, 1])
        rng_m2 = np.random.default_rng([semente, indice, 2])

        base_ttfb = extrair_serie(amostras_warm, VERSAO_BASE, tela, "ttfb_ms")
        nova_ttfb = extrair_serie(amostras_warm, VERSAO_NOVA, tela, "ttfb_ms")
        base_total = extrair_serie(amostras_warm, VERSAO_BASE, tela, "tempo_total_ms")
        nova_total = extrair_serie(amostras_warm, VERSAO_NOVA, tela, "tempo_total_ms")

        resultado_m1[tela] = comparar_serie_desempenho(base_ttfb, nova_ttfb, rng_m1, n_bootstrap)
        resultado_m2[tela] = comparar_serie_desempenho(base_total, nova_total, rng_m2, n_bootstrap)

        # Análise de cold, se disponível
        if amostras_cold:
            c_base = extrair_serie(amostras_cold, VERSAO_BASE, tela, "ttfb_ms")
            c_nova = extrair_serie(amostras_cold, VERSAO_NOVA, tela, "ttfb_ms")
            desc_c_base = descrever_metricas(c_base)
            desc_c_nova = descrever_metricas(c_nova)

            penalidade_base = (
                round(desc_c_base["mediana_ms"] / resultado_m1[tela][VERSAO_BASE]["mediana_ms"], 2)
                if resultado_m1[tela][VERSAO_BASE]["mediana_ms"] > 0
                else 1.0
            )
            penalidade_nova = (
                round(desc_c_nova["mediana_ms"] / resultado_m1[tela][VERSAO_NOVA]["mediana_ms"], 2)
                if resultado_m1[tela][VERSAO_NOVA]["mediana_ms"] > 0
                else 1.0
            )

            resultado_cold[tela] = {
                VERSAO_BASE: {
                    **desc_c_base,
                    "penalidade_cache_frio": penalidade_base,
                },
                VERSAO_NOVA: {
                    **desc_c_nova,
                    "penalidade_cache_frio": penalidade_nova,
                },
                "razao_medianas_cold": (
                    round(desc_c_nova["mediana_ms"] / desc_c_base["mediana_ms"], 3)
                    if desc_c_base["mediana_ms"] > 0
                    else 1.0
                ),
            }

    # Ajuste de Holm-Bonferroni entre as 4 telas para M1 e M2
    ajustados_m1 = ajustar_holm([resultado_m1[t]["mann_whitney"]["p"] for t, _ in TELAS_S02])
    ajustados_m2 = ajustar_holm([resultado_m2[t]["mann_whitney"]["p"] for t, _ in TELAS_S02])

    for (tela, _), p_holm1, p_holm2 in zip(TELAS_S02, ajustados_m1, ajustados_m2):
        resultado_m1[tela]["mann_whitney"]["p_holm"] = p_holm1
        resultado_m2[tela]["mann_whitney"]["p_holm"] = p_holm2

    return {
        "m1_ttfb": resultado_m1,
        "m2_tempo_total": resultado_m2,
        "cold_ttfb": resultado_cold,
    }


# --------------------------------------------------------------------------- #
# M3 (Taxa de Erros HTTP)
# --------------------------------------------------------------------------- #


def analisar_erros_s02(
    amostras_warm: list[dict[str, Any]],
    amostras_cold: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """M3: Proporção de respostas com erro (status >= 500) com IC 95% de Wilson e teste."""
    todas = list(amostras_warm) + (list(amostras_cold) if amostras_cold else [])
    contagens = {}
    for versao in VERSOES:
        status = [a["status_http"] for a in todas if a["versao"] == versao]
        n_total = len(status)
        k_erros = sum(1 for s in status if s >= 500)
        inf_w, sup_w = wilson(k_erros, n_total) if n_total > 0 else (0.0, 0.0)
        contagens[versao] = {
            "erros": k_erros,
            "n": n_total,
            "proporcao": round(k_erros / n_total, 4) if n_total > 0 else 0.0,
            "ic95_wilson": [round(inf_w, 4), round(sup_w, 4)],
        }

    base = contagens[VERSAO_BASE]
    nova = contagens[VERSAO_NOVA]
    comparacao = comparar_proporcoes(base["erros"], base["n"], nova["erros"], nova["n"])

    return {
        "por_versao": contagens,
        "comparacao": comparacao,
    }


# --------------------------------------------------------------------------- #
# M4 (Acessibilidade WCAG 2.1 AA / axe-core)
# --------------------------------------------------------------------------- #


def analisar_acessibilidade_s02(
    relatorios: dict[tuple[str, str], dict[str, Any]],
) -> dict[str, Any]:
    """M4: Contagens por severidade e teste de Wilcoxon pareado por Regra WCAG (#175).

    Justificativa metodológica (#175):
    No piloto, com 4 telas pareadas, o Wilcoxon tinha p mínimo de 2/2^4 = 0,125 (> 0,05).
    Ao adotar a 'Regra WCAG' (ou 'Regra WCAG × Tela') como unidade pareada, cada regra
    com violação no axe-core tem a contagem de nós afetados comparada entre 4.5 e 5.3.
    O teste só é aplicável (e só tem poder) se houver regras com diferença não nula;
    com todas as diferenças iguais a zero, o resultado é descritivo.
    """
    por_tela = {
        tela: {versao: relatorios[(versao, tela)]["total_violacoes"] for versao in VERSOES}
        for tela, _ in TELAS_S02
    }
    severidade = {
        versao: {
            nivel: sum(
                relatorios[(versao, tela)]["por_impacto"].get(nivel, 0) for tela, _ in TELAS_S02
            )
            for nivel in SEVERIDADES
        }
        for versao in VERSOES
    }

    # Unidade Pareada 1: Regra WCAG agregada entre todas as telas
    regras_vistas: set[str] = set()
    contagem_por_regra: dict[str, dict[str, int]] = {}

    for (versao, tela), rel in relatorios.items():
        for v in rel.get("violacoes", []):
            rid = v["id"]
            regras_vistas.add(rid)
            contagem_por_regra.setdefault(rid, {v_nome: 0 for v_nome in VERSOES})
            # Soma nós afetados ou ocorrência
            contagem_por_regra[rid][versao] += v.get("nos_afetados", 1)

    # Preenche regras aprovadas/zero que aparecem em alguma versão
    for rid, dados in contagem_por_regra.items():
        for v in VERSOES:
            dados.setdefault(v, 0)

    # Unidade Pareada 2: Regra WCAG × Tela
    contagem_regra_tela: dict[tuple[str, str], dict[str, int]] = {}
    for tela, _ in TELAS_S02:
        for rid in regras_vistas:
            contagem_regra_tela[(rid, tela)] = {VERSAO_BASE: 0, VERSAO_NOVA: 0}

    for (versao, tela), rel in relatorios.items():
        for v in rel.get("violacoes", []):
            rid = v["id"]
            contagem_regra_tela[(rid, tela)][versao] += v.get("nos_afetados", 1)

    # Executa Wilcoxon sobre a unidade pareada principal: Regra WCAG
    diferencas_regras = [
        contagem_por_regra[rid][VERSAO_NOVA] - contagem_por_regra[rid][VERSAO_BASE]
        for rid in sorted(contagem_por_regra)
    ]
    nao_nulas_regras = [d for d in diferencas_regras if d != 0]

    teste_wilcoxon_regras: dict[str, Any]
    if nao_nulas_regras:
        teste_w = stats.wilcoxon(nao_nulas_regras, alternative="two-sided")
        teste_wilcoxon_regras = {
            "aplicavel": True,
            "unidade": "regra_wcag",
            "total_regras_auditadas": len(contagem_por_regra),
            "pares_com_diferenca": len(nao_nulas_regras),
            "p_minimo_possivel": p_minimo_wilcoxon(len(nao_nulas_regras)),
            "estatistica_w": float(teste_w.statistic),
            "p": float(teste_w.pvalue),
            "direcao": "melhoria_5.3" if np.median(nao_nulas_regras) < 0 else "degradacao_5.3",
        }
    else:
        teste_wilcoxon_regras = {
            "aplicavel": False,
            "motivo": "todas as diferenças pareadas por regra são zero",
        }

    # Também executa sobre Regra × Tela para referência detalhada
    diferencas_regra_tela = [
        dados[VERSAO_NOVA] - dados[VERSAO_BASE] for dados in contagem_regra_tela.values()
    ]
    nao_nulas_rt = [d for d in diferencas_regra_tela if d != 0]
    teste_wilcoxon_rt: dict[str, Any]
    if nao_nulas_rt:
        teste_rt = stats.wilcoxon(nao_nulas_rt, alternative="two-sided")
        teste_wilcoxon_rt = {
            "aplicavel": True,
            "unidade": "regra_wcag_por_tela",
            "pares_com_diferenca": len(nao_nulas_rt),
            "p_minimo_possivel": p_minimo_wilcoxon(len(nao_nulas_rt)),
            "estatistica_w": float(teste_rt.statistic),
            "p": float(teste_rt.pvalue),
        }
    else:
        teste_wilcoxon_rt = {"aplicavel": False, "motivo": "sem diferenças"}

    return {
        "justificativa_unidade_pareada": (
            "No piloto S01, o pareamento em N=4 telas limitava o p-valor mínimo do Wilcoxon "
            "a 0,125. Na S02, a unidade pareada é a 'Regra WCAG' (nós afetados por regra, somados "
            "entre telas). O pareamento só tem poder se houver regras com contagens diferentes entre "
            "as versões: o teste exige ao menos 5 regras com diferença não nula para p < 0,05 "
            "(2/2^5 = 0,0625 já excede, 2/2^6 = 0,03125 é o primeiro viável). Quando todas as "
            "diferenças são zero, o Wilcoxon não é aplicável e o resultado é apenas descritivo."
        ),
        "violacoes_por_tela": por_tela,
        "violacoes_por_severidade": severidade,
        "violacoes_por_regra": contagem_por_regra,
        "wilcoxon_regra_wcag": teste_wilcoxon_regras,
        "wilcoxon_regra_por_tela": teste_wilcoxon_rt,
    }


# --------------------------------------------------------------------------- #
# Execução da Análise
# --------------------------------------------------------------------------- #


def analisar_sensibilidade_sem_primeira_repeticao(
    amostras_warm: list[dict[str, Any]],
    semente: int = SEMENTE_S02,
    n_bootstrap: int = N_BOOTSTRAP_S02,
) -> dict[str, Any]:
    """M1 sem a repetição 1 (#182): a 1ª requisição de cada tela absorve efeitos de aquecimento.

    Na coleta real, a repetição 1 da série ``warm`` apresentou TTFB bem acima da mediana
    (efeito de 1ª requisição). Esta análise de sensibilidade confere se as conclusões de M1
    dependem desse ponto.
    """
    filtradas = [a for a in amostras_warm if a["repeticao"] > 1]
    resultado: dict[str, Any] = {}
    for indice, (tela, _) in enumerate(TELAS_S02):
        rng = np.random.default_rng([semente, indice, 3])
        base = extrair_serie(filtradas, VERSAO_BASE, tela, "ttfb_ms")
        nova = extrair_serie(filtradas, VERSAO_NOVA, tela, "ttfb_ms")
        resultado[tela] = comparar_serie_desempenho(base, nova, rng, n_bootstrap)
    ajustados = ajustar_holm([resultado[t]["mann_whitney"]["p"] for t, _ in TELAS_S02])
    for (tela, _), p_holm in zip(TELAS_S02, ajustados):
        resultado[tela]["mann_whitney"]["p_holm"] = p_holm
    return resultado


def _formatar_fonte_relativa(diretorio: Path) -> str:
    """Formata o diretório de entrada relativo a RAIZ_LAB05 em POSIX para não vazar caminhos locais."""
    try:
        return diretorio.resolve().relative_to(RAIZ_LAB05.resolve()).as_posix()
    except ValueError:
        return diretorio.as_posix()


def _ler_origem_resumo(diretorio: Path) -> str:
    """Lê meta.origem de resumo_s02.json, retornando 'simulado' se ausente."""
    caminho_resumo = diretorio / NOME_JSON_S02
    if not caminho_resumo.is_file():
        return "simulado"
    resumo = json.loads(caminho_resumo.read_text(encoding="utf-8"))
    return str(resumo.get("meta", {}).get("origem", "simulado"))


def analisar_s02(
    diretorio: Path = DIR_DADOS_S02,
    semente: int = SEMENTE_S02,
    n_bootstrap: int = N_BOOTSTRAP_S02,
    exigir_real: bool = True,
) -> dict[str, Any]:
    """Executa a validação e a análise completa da S02."""
    problemas = validar_diretorio_s02(diretorio, repeticoes=80, exigir_real=exigir_real)
    if not exigir_real:
        problemas.extend(validar_axe(diretorio / "axe", telas=TELAS_S02))
    if problemas:
        raise ValueError("Dados da S02 inválidos:\n" + "\n".join(problemas))

    amostras_warm = ler_amostras_s02(diretorio / NOME_CSV_S02)
    caminho_cold = diretorio / NOME_CSV_COLD
    amostras_cold = ler_amostras_s02(caminho_cold) if caminho_cold.is_file() else None
    relatorios_axe = ler_axe_s02(diretorio)

    desempenho = analisar_desempenho_s02(
        amostras_warm, amostras_cold, semente=semente, n_bootstrap=n_bootstrap
    )
    erros = analisar_erros_s02(amostras_warm, amostras_cold)
    acessibilidade = analisar_acessibilidade_s02(relatorios_axe)

    origem = _ler_origem_resumo(diretorio)
    fonte = f"{_formatar_fonte_relativa(diretorio)} (validado por validar_s02.py)"
    meta: dict[str, Any] = {
        "origem": origem,
        "fonte": fonte,
        "alfa": ALFA,
        "n_warm_por_celula": 80,
        "n_cold_por_celula": len(amostras_cold) // (len(TELAS_S02) * len(VERSOES)) if amostras_cold else 0,
        "semente": semente,
        "n_bootstrap": n_bootstrap,
        "numpy": np.__version__,
        "scipy": scipy.__version__,
    }
    if origem != "real":
        meta["status"] = "validação de pipeline com dados simulados"

    return {
        "meta": meta,
        "desempenho_http": desempenho,
        "erros_http": erros,
        "acessibilidade": acessibilidade,
        "sensibilidade_sem_rep1": analisar_sensibilidade_sem_primeira_repeticao(
            amostras_warm, semente=semente, n_bootstrap=n_bootstrap
        ),
    }


def formatar_resumo_s02(analise: dict[str, Any]) -> str:
    """Gera sumário textual legível para terminal das métricas S02."""
    linhas = [
        "=" * 82,
        f"{'TELA':<16}{'MED 4.5':>10}{'MED 5.3':>10}{'RAZÃO':>8}{'CLIFF d':>9}{'IC95% d':>18}{'p HOLM':>10}",
        "-" * 82,
    ]
    ttfb = analise["desempenho_http"]["m1_ttfb"]
    for tela, _ in TELAS_S02:
        r = ttfb[tela]
        d = r["delta_cliff"]
        mw = r["mann_whitney"]
        linhas.append(
            f"{tela:<16}"
            f"{r[VERSAO_BASE]['mediana_ms']:>10.2f}"
            f"{r[VERSAO_NOVA]['mediana_ms']:>10.2f}"
            f"{r['razao_medianas']:>8.3f}"
            f"{d['d']:>9.2f}"
            f" [{d['ic95'][0]:>6.2f}, {d['ic95'][1]:>6.2f}]"
            f"{mw['p_holm']:>10.4f}"
        )
    linhas.append("=" * 82)
    return "\n".join(linhas)


def construir_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--dir", type=Path, default=DIR_DADOS_S02, help="pasta dos dados da S02")
    parser.add_argument(
        "--saida", type=Path, default=None, help="arquivo de saída (padrão: <dir>/analise_s02.json)"
    )
    parser.add_argument("--semente", type=int, default=SEMENTE_S02)
    parser.add_argument("--n-bootstrap", type=int, default=N_BOOTSTRAP_S02)
    parser.add_argument(
        "--permitir-simulado",
        action="store_true",
        help="Permite analisar dados simulados (validação de pipeline)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = construir_parser().parse_args(argv)
    try:
        resultado = analisar_s02(
            diretorio=args.dir,
            semente=args.semente,
            n_bootstrap=args.n_bootstrap,
            exigir_real=not args.permitir_simulado,
        )
    except ValueError as erro:
        print(erro, file=sys.stderr)
        return 1

    saida = args.saida or (args.dir / ARQUIVO_SAIDA_S02)
    saida.write_text(json.dumps(resultado, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(formatar_resumo_s02(resultado))
    print(f"\nAnálise S02 gravada em {saida}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

