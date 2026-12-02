"""Testes da análise estatística da Sprint S02 (#175)."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

import analisar_s02 as as02
import coleta_piloto as cp
import coleta_s02 as cs


def test_descrever_metricas_calcula_corretamente():
    dados = [10.0, 20.0, 30.0, 40.0, 50.0]
    res = as02.descrever_metricas(dados)
    assert res["n"] == 5
    assert res["mediana_ms"] == 30.0
    assert res["p50_ms"] == 30.0
    assert res["media_ms"] == 30.0
    assert res["iqr_ms"] == 20.0
    assert res["desvio_padrao_ms"] == round(float(np.std(dados, ddof=1)), 2)


def test_descrever_metricas_vazio():
    res = as02.descrever_metricas([])
    assert res["n"] == 0
    assert res["mediana_ms"] == 0.0


def test_comparar_serie_desempenho_reprodutibilidade():
    rng1 = np.random.default_rng(175)
    rng2 = np.random.default_rng(175)
    base = [10.0, 12.0, 14.0, 16.0, 18.0]
    nova = [15.0, 17.0, 19.0, 21.0, 23.0]

    res1 = as02.comparar_serie_desempenho(base, nova, rng1, n_bootstrap=1000)
    res2 = as02.comparar_serie_desempenho(base, nova, rng2, n_bootstrap=1000)

    assert res1["razao_medianas"] == res2["razao_medianas"]
    assert res1["delta_cliff"]["d"] == res2["delta_cliff"]["d"]
    assert res1["delta_cliff"]["ic95"] == res2["delta_cliff"]["ic95"]
    assert res1["mann_whitney"]["p"] == res2["mann_whitney"]["p"]


def test_analisar_erros_s02_calcula_wilson_e_fisher():
    amostras_warm = [
        {"versao": "4.5_lts", "status_http": 200},
        {"versao": "4.5_lts", "status_http": 500},
        {"versao": "5.3_lts", "status_http": 200},
        {"versao": "5.3_lts", "status_http": 200},
    ]
    res = as02.analisar_erros_s02(amostras_warm)
    assert res["por_versao"]["4.5_lts"]["erros"] == 1
    assert res["por_versao"]["5.3_lts"]["erros"] == 0
    assert res["comparacao"]["teste"] == "fisher_exato"
    assert "p" in res["comparacao"]


def test_analisar_acessibilidade_s02_pareamento_regra_wcag():
    """#175: Garante que o pareamento por regra WCAG resolve o limite de poder do piloto."""
    relatorios = {
        ("4.5_lts", "login"): {
            "total_violacoes": 2,
            "por_impacto": {"critical": 1, "serious": 1, "moderate": 0, "minor": 0, "indefinido": 0},
            "violacoes": [
                {"id": "color-contrast", "nos_afetados": 2, "impacto": "serious"},
                {"id": "label", "nos_afetados": 1, "impacto": "critical"},
            ],
        },
        ("5.3_lts", "login"): {
            "total_violacoes": 1,
            "por_impacto": {"critical": 1, "serious": 0, "moderate": 0, "minor": 0, "indefinido": 0},
            "violacoes": [
                {"id": "label", "nos_afetados": 1, "impacto": "critical"},
            ],
        },
    }
    # Preenche as outras telas vazias
    for tela, _ in cs.TELAS_S02:
        for v in ("4.5_lts", "5.3_lts"):
            relatorios.setdefault(
                (v, tela),
                {
                    "total_violacoes": 0,
                    "por_impacto": {"critical": 0, "serious": 0, "moderate": 0, "minor": 0, "indefinido": 0},
                    "violacoes": [],
                },
            )

    res = as02.analisar_acessibilidade_s02(relatorios)
    assert "wilcoxon_regra_wcag" in res
    assert res["violacoes_por_regra"]["color-contrast"]["4.5_lts"] == 2
    assert res["violacoes_por_regra"]["color-contrast"]["5.3_lts"] == 0


def _criar_dataset_real_tmp(tmp_path: Path) -> Path:
    amostras = cs.coletar_amostras_simuladas_s02(n_repeticoes=80, semente=175)
    meta = {"origem": "real", "releases_moodle": {"4.5_lts": "4.5.16", "5.3_lts": "5.3.1"}}
    cp.salvar_dados_piloto(
        amostras,
        tmp_path,
        meta=meta,
        telas=cs.TELAS_S02,
        nome_csv=cs.NOME_CSV_S02,
        nome_json=cs.NOME_JSON_S02,
    )
    destino_axe = tmp_path / "axe"
    destino_axe.mkdir(exist_ok=True)
    for versao in cp.VERSOES:
        for tela, rota in cs.TELAS_S02:
            (destino_axe / f"{versao}_{tela}.json").write_text(
                json.dumps(
                    {
                        "versao": versao,
                        "tela": tela,
                        "rota": rota,
                        "total_violacoes": 0,
                        "por_impacto": {
                            "critical": 0,
                            "serious": 0,
                            "moderate": 0,
                            "minor": 0,
                            "indefinido": 0,
                        },
                        "regras_aprovadas": 22,
                        "violacoes": [],
                    }
                ),
                encoding="utf-8",
            )
    return tmp_path


def test_analisar_s02_execucao_completa_e_saida():
    """Executa a análise sobre os dados simulados da S02 (validação de pipeline) e confere estrutura."""
    resultado = as02.analisar_s02(
        cs.DIR_DADOS_S02_SIMULADO, semente=175, n_bootstrap=1000, exigir_real=False
    )

    assert "meta" in resultado
    assert resultado["meta"]["origem"] == "simulado"
    assert resultado["meta"]["status"] == "validação de pipeline com dados simulados"
    assert "desempenho_http" in resultado
    assert "m1_ttfb" in resultado["desempenho_http"]
    assert "m2_tempo_total" in resultado["desempenho_http"]
    assert "cold_ttfb" in resultado["desempenho_http"]
    assert "erros_http" in resultado
    assert "acessibilidade" in resultado

    # Confere todas as 4 telas da S02
    for tela, _ in cs.TELAS_S02:
        m1 = resultado["desempenho_http"]["m1_ttfb"][tela]
        assert "p_holm" in m1["mann_whitney"]
        assert "d" in m1["delta_cliff"]
        assert m1["4.5_lts"]["n"] == 80
        assert m1["5.3_lts"]["n"] == 80


def test_analisar_s02_aceita_dados_reais_por_padrao(tmp_path):
    """Garante que o caminho padrão (exigir_real=True) aceita dados reais sem --permitir-simulado."""
    dados_reais = _criar_dataset_real_tmp(tmp_path)
    resultado = as02.analisar_s02(dados_reais, semente=175, n_bootstrap=100)
    assert resultado["meta"]["origem"] == "real"
    assert "status" not in resultado["meta"]

    saida = tmp_path / "analise_real.json"
    cod = as02.main(["--dir", str(dados_reais), "--saida", str(saida), "--n-bootstrap", "100"])
    assert cod == 0
    carregado = json.loads(saida.read_text(encoding="utf-8"))
    assert carregado["meta"]["origem"] == "real"
    assert "status" not in carregado["meta"]


def test_analisar_s02_recusa_simulado_sem_flag():
    """Garante que dados simulados são recusados por padrão (exigir_real=True)."""
    with pytest.raises(ValueError, match="meta.origem"):
        as02.analisar_s02(cs.DIR_DADOS_S02_SIMULADO)
    assert as02.main(["--dir", str(cs.DIR_DADOS_S02_SIMULADO)]) == 1


def test_main_analisar_s02_cli(tmp_path):
    saida = tmp_path / "analise_teste.json"
    cod = as02.main(
        [
            "--dir",
            str(cs.DIR_DADOS_S02_SIMULADO),
            "--saida",
            str(saida),
            "--n-bootstrap",
            "500",
            "--permitir-simulado",
        ]
    )
    assert cod == 0
    assert saida.is_file()
    carregado = json.loads(saida.read_text(encoding="utf-8"))
    assert carregado["meta"]["semente"] == 175
    assert carregado["meta"]["origem"] == "simulado"



def test_sensibilidade_sem_primeira_repeticao_remove_repeticao_1():
    """#182: a análise de sensibilidade usa 79 de 80 repetições por célula."""
    amostras = as02.ler_amostras_s02(cs.DIR_DADOS_S02_SIMULADO / cs.NOME_CSV_S02)
    res = as02.analisar_sensibilidade_sem_primeira_repeticao(amostras, n_bootstrap=100)
    for tela, _ in cs.TELAS_S02:
        assert res[tela]["4.5_lts"]["n"] == 79
        assert res[tela]["5.3_lts"]["n"] == 79
        assert "p_holm" in res[tela]["mann_whitney"]


def test_wilcoxon_nao_aplicavel_quando_todas_as_diferencas_sao_zero():
    """#182: com violações idênticas nas duas versões, M4 é descritivo (sem teste)."""
    vazio = {
        "total_violacoes": 0,
        "por_impacto": {"critical": 0, "serious": 0, "moderate": 0, "minor": 0, "indefinido": 0},
        "violacoes": [],
    }
    igual = {
        "total_violacoes": 1,
        "por_impacto": {"critical": 0, "serious": 1, "moderate": 0, "minor": 0, "indefinido": 0},
        "violacoes": [{"id": "aria-hidden-focus", "nos_afetados": 5, "impacto": "serious"}],
    }
    relatorios = {}
    for versao in ("4.5_lts", "5.3_lts"):
        for tela, _ in cs.TELAS_S02:
            relatorios[(versao, tela)] = igual if tela == "tentativa_quiz" else vazio
    res = as02.analisar_acessibilidade_s02(relatorios)
    assert res["wilcoxon_regra_wcag"]["aplicavel"] is False
    assert res["wilcoxon_regra_por_tela"]["aplicavel"] is False


def test_analise_real_versionada_coincide_com_recalculo():
    """#182: analise_s02.json em dados/reais/ bate com o recálculo sobre o CSV real."""
    caminho = cs.DIR_DADOS_S02 / "analise_s02.json"
    versionado = json.loads(caminho.read_text(encoding="utf-8"))
    assert versionado["meta"]["origem"] == "real"
    recalculado = as02.analisar_s02(cs.DIR_DADOS_S02, semente=175, n_bootstrap=100)
    for tela, _ in cs.TELAS_S02:
        a = versionado["desempenho_http"]["m1_ttfb"][tela]
        b = recalculado["desempenho_http"]["m1_ttfb"][tela]
        for versao in ("4.5_lts", "5.3_lts"):
            assert a[versao] == b[versao]
        assert a["mann_whitney"] == b["mann_whitney"]
        assert a["delta_cliff"]["d"] == b["delta_cliff"]["d"]
    assert versionado["acessibilidade"]["violacoes_por_regra"] == (
        recalculado["acessibilidade"]["violacoes_por_regra"]
    )
