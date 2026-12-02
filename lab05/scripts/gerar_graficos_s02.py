"""Gera os gráficos da S02 (#183) a partir de ``dados/reais/``.

Figuras (PNG, em ``lab05/figuras/`` por padrão):

- ``ttfb_warm_boxplot.png``: TTFB ``warm`` por tela e versão (N = 80 por célula);
- ``ttfb_cold_vs_warm.png``: mediana do TTFB ``cold`` e ``warm`` por tela e versão (escala log);
- ``axe_violacoes_por_regra.png``: nós afetados por regra WCAG violada, por versão;
- ``ttfb_razao_medianas.png``: razão de medianas 5.3/4.5 por tela, com Δ de Cliff e IC 95%.

Todas as figuras usam só os arquivos versionados (CSV, axe e ``analise_s02.json``),
sem sorteios, então a saída é reproduzível.

Uso::

    python scripts/gerar_graficos_s02.py [--dir dados/reais] [--saida figuras]

Requer ``matplotlib`` (``pip install matplotlib`` ou ``--extra graficos``).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")  # backend sem janela, funciona em CI e no terminal
import matplotlib.pyplot as plt  # noqa: E402

from coleta_piloto import RAIZ_LAB05, VERSOES  # noqa: E402
from coleta_s02 import NOME_CSV_COLD, NOME_CSV_S02, TELAS_S02, DIR_DADOS_S02  # noqa: E402
from validar_piloto import ler_csv, tipar_linha  # noqa: E402

DIR_FIGURAS = RAIZ_LAB05 / "figuras"
ROTULOS = {"4.5_lts": "Moodle 4.5 LTS", "5.3_lts": "Moodle 5.3 LTS"}
CORES = {"4.5_lts": "#4C72B0", "5.3_lts": "#DD8452"}
TELAS = [nome for nome, _ in TELAS_S02]


def _ler(caminho: Path) -> list[dict[str, Any]]:
    _, linhas = ler_csv(caminho)
    return [tipar_linha(linha) for linha in linhas]


def _serie(amostras: list[dict[str, Any]], versao: str, tela: str) -> list[float]:
    return [a["ttfb_ms"] for a in amostras if a["versao"] == versao and a["tela"] == tela]


def _mediana(valores: list[float]) -> float:
    ordenados = sorted(valores)
    n = len(ordenados)
    meio = n // 2
    return ordenados[meio] if n % 2 else (ordenados[meio - 1] + ordenados[meio]) / 2


def grafico_boxplot_warm(amostras: list[dict[str, Any]], destino: Path) -> Path:
    fig, ax = plt.subplots(figsize=(9, 5))
    largura = 0.35
    for i, versao in enumerate(VERSOES):
        posicoes = [j + (i - 0.5) * largura * 1.1 for j in range(len(TELAS))]
        dados = [_serie(amostras, versao, tela) for tela in TELAS]
        caixa = ax.boxplot(
            dados, positions=posicoes, widths=largura, patch_artist=True, showfliers=True,
            flierprops={"markersize": 3, "alpha": 0.5},
        )
        for corpo in caixa["boxes"]:
            corpo.set_facecolor(CORES[versao])
            corpo.set_alpha(0.8)
        for mediana in caixa["medians"]:
            mediana.set_color("black")
        ax.plot([], [], color=CORES[versao], linewidth=8, label=ROTULOS[versao])
    ax.set_xticks(range(len(TELAS)))
    ax.set_xticklabels(TELAS)
    ax.set_ylabel("TTFB (ms)")
    ax.set_title("TTFB warm por tela e versão (N = 80 por célula)")
    ax.legend()
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    caminho = destino / "ttfb_warm_boxplot.png"
    fig.savefig(caminho, dpi=150)
    plt.close(fig)
    return caminho


def grafico_cold_vs_warm(
    warm: list[dict[str, Any]], cold: list[dict[str, Any]], destino: Path
) -> Path:
    fig, ax = plt.subplots(figsize=(9, 5))
    largura = 0.2
    posicoes_base = list(range(len(TELAS)))
    ordem = [(v, c) for v in VERSOES for c in ("warm", "cold")]
    for k, (versao, cache) in enumerate(ordem):
        fonte = warm if cache == "warm" else cold
        medianas = [_mediana(_serie(fonte, versao, tela)) for tela in TELAS]
        x = [p + (k - 1.5) * largura for p in posicoes_base]
        barras = ax.bar(
            x, medianas, width=largura, color=CORES[versao],
            alpha=1.0 if cache == "cold" else 0.55,
            label=f"{ROTULOS[versao]} ({cache})",
        )
        ax.bar_label(barras, fmt="%.0f", fontsize=7, padding=1)
    ax.set_yscale("log")
    ax.set_xticks(posicoes_base)
    ax.set_xticklabels(TELAS)
    ax.set_ylabel("Mediana do TTFB (ms, escala log)")
    ax.set_title("TTFB: cache frio (N = 10) vs. quente (N = 80)")
    ax.legend(fontsize=8)
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    caminho = destino / "ttfb_cold_vs_warm.png"
    fig.savefig(caminho, dpi=150)
    plt.close(fig)
    return caminho


def grafico_axe_por_regra(analise: dict[str, Any], destino: Path) -> Path:
    por_regra = analise["acessibilidade"]["violacoes_por_regra"]
    fig, ax = plt.subplots(figsize=(8, 4.5))
    regras = sorted(por_regra)
    if not regras:
        ax.text(0.5, 0.5, "Nenhuma violação WCAG detectada pelo axe-core", ha="center", va="center")
        ax.set_axis_off()
    else:
        largura = 0.35
        for i, versao in enumerate(VERSOES):
            x = [j + (i - 0.5) * largura for j in range(len(regras))]
            valores = [por_regra[r].get(versao, 0) for r in regras]
            barras = ax.bar(x, valores, width=largura, color=CORES[versao], label=ROTULOS[versao])
            ax.bar_label(barras, fontsize=8, padding=1)
        ax.set_xticks(range(len(regras)))
        ax.set_xticklabels(regras, rotation=15, ha="right")
        ax.set_ylabel("Nós afetados")
        ax.legend()
        ax.grid(axis="y", alpha=0.3)
    ax.set_title("Violações WCAG 2.1 AA por regra (axe-core, soma das 4 telas)")
    fig.tight_layout()
    caminho = destino / "axe_violacoes_por_regra.png"
    fig.savefig(caminho, dpi=150)
    plt.close(fig)
    return caminho


def grafico_razao_medianas(analise: dict[str, Any], destino: Path) -> Path:
    m1 = analise["desempenho_http"]["m1_ttfb"]
    fig, ax = plt.subplots(figsize=(8, 4.5))
    razoes = [m1[t]["razao_medianas"] for t in TELAS]
    barras = ax.bar(TELAS, [(r - 1) * 100 for r in razoes], color="#DD8452")
    for barra, tela in zip(barras, TELAS):
        d = m1[tela]["delta_cliff"]
        ax.annotate(
            f"{m1[tela]['variacao_percentual']:+.1f}%\nΔ={d['d']:.2f}\n[{d['ic95'][0]:.2f}; {d['ic95'][1]:.2f}]",
            (barra.get_x() + barra.get_width() / 2, barra.get_height()),
            ha="center", va="bottom", fontsize=8,
        )
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_ylabel("Variação da mediana do TTFB, 5.3 vs 4.5 (%)")
    ax.set_title("Variação do TTFB warm (5.3 em relação ao 4.5)")
    ax.set_ylim(0, max((r - 1) * 100 for r in razoes) * 1.35)
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    caminho = destino / "ttfb_razao_medianas.png"
    fig.savefig(caminho, dpi=150)
    plt.close(fig)
    return caminho


def gerar_graficos(diretorio: Path = DIR_DADOS_S02, destino: Path = DIR_FIGURAS) -> list[Path]:
    """Gera as 4 figuras e devolve seus caminhos (levanta FileNotFoundError se faltar dado)."""
    caminho_analise = diretorio / "analise_s02.json"
    for obrigatorio in (diretorio / NOME_CSV_S02, diretorio / NOME_CSV_COLD, caminho_analise):
        if not obrigatorio.is_file():
            raise FileNotFoundError(f"arquivo ausente: {obrigatorio}")
    warm = _ler(diretorio / NOME_CSV_S02)
    cold = _ler(diretorio / NOME_CSV_COLD)
    analise = json.loads(caminho_analise.read_text(encoding="utf-8"))
    destino.mkdir(parents=True, exist_ok=True)
    return [
        grafico_boxplot_warm(warm, destino),
        grafico_cold_vs_warm(warm, cold, destino),
        grafico_razao_medianas(analise, destino),
        grafico_axe_por_regra(analise, destino),
    ]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Gera os gráficos da S02")
    parser.add_argument("--dir", type=Path, default=DIR_DADOS_S02)
    parser.add_argument("--saida", type=Path, default=DIR_FIGURAS)
    args = parser.parse_args(argv)
    try:
        caminhos = gerar_graficos(args.dir, args.saida)
    except FileNotFoundError as erro:
        print(erro, file=sys.stderr)
        return 1
    for caminho in caminhos:
        print(f"Gerado: {caminho}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
