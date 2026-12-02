"""Testes da geração de gráficos da S02 (#183)."""

from __future__ import annotations

import pytest

pytest.importorskip("matplotlib")

import coleta_s02 as cs  # noqa: E402
import gerar_graficos_s02 as gg  # noqa: E402


def test_gerar_graficos_cria_4_figuras_png(tmp_path):
    caminhos = gg.gerar_graficos(cs.DIR_DADOS_S02, tmp_path)
    nomes = {c.name for c in caminhos}
    assert nomes == {
        "ttfb_warm_boxplot.png",
        "ttfb_cold_vs_warm.png",
        "ttfb_razao_medianas.png",
        "axe_violacoes_por_regra.png",
    }
    for caminho in caminhos:
        assert caminho.is_file()
        assert caminho.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


def test_gerar_graficos_falha_sem_dados(tmp_path):
    with pytest.raises(FileNotFoundError):
        gg.gerar_graficos(tmp_path / "inexistente", tmp_path / "figs")
    assert gg.main(["--dir", str(tmp_path / "inexistente"), "--saida", str(tmp_path)]) == 1


def test_mediana_par_e_impar():
    assert gg._mediana([3.0, 1.0, 2.0]) == 2.0
    assert gg._mediana([4.0, 1.0, 3.0, 2.0]) == 2.5
