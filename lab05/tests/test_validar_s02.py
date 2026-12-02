"""Testes do validador S02."""

from __future__ import annotations

import json

import pytest

import coleta_piloto as cp
import coleta_s02 as cs
import validar_s02 as vs


def _gravar_s02(tmp_path, meta=None, axe=False, repeticoes=4, com_cold=False):
    amostras = cs.coletar_amostras_simuladas_s02(n_repeticoes=repeticoes)
    cp.salvar_dados_piloto(
        amostras,
        tmp_path,
        meta=meta,
        telas=cs.TELAS_S02,
        nome_csv=cs.NOME_CSV_S02,
        nome_json=cs.NOME_JSON_S02,
    )
    if com_cold:
        amostras_c = cs.coletar_amostras_simuladas_s02_cold(n_repeticoes=2)
        cp.salvar_dados_piloto(
            amostras_c,
            tmp_path,
            meta=meta,
            telas=cs.TELAS_S02,
            nome_csv=cs.NOME_CSV_COLD,
            nome_json=cs.NOME_JSON_COLD,
        )
    if axe:
        destino = tmp_path / "axe"
        destino.mkdir(exist_ok=True)
        for versao in cp.VERSOES:
            for tela, rota in cs.TELAS_S02:
                (destino / f"{versao}_{tela}.json").write_text(
                    json.dumps(
                        {
                            "versao": versao,
                            "tela": tela,
                            "rota": rota,
                            "total_violacoes": 0,
                            "por_impacto": {"critical": 0, "serious": 0, "moderate": 0, "minor": 0, "indefinido": 0},
                            "regras_aprovadas": 22,
                            "violacoes": [],
                        }
                    ),
                    encoding="utf-8",
                )
    return tmp_path


def test_dados_s02_simulados_passam_com_permitir_simulado(tmp_path):
    _gravar_s02(tmp_path, repeticoes=4)
    assert vs.validar_diretorio_s02(tmp_path, repeticoes=4, exigir_real=False) == []
    assert vs.main(["--dir", str(tmp_path), "--repeticoes", "4", "--permitir-simulado"]) == 0


def test_dados_s02_simulados_recusados_sem_permitir_simulado(tmp_path):
    _gravar_s02(tmp_path, meta={"origem": "simulado"}, axe=True, repeticoes=2)
    problemas = vs.validar_diretorio_s02(tmp_path, repeticoes=2, exigir_real=True)
    assert any("meta.origem" in p for p in problemas)
    assert vs.main(["--dir", str(tmp_path), "--repeticoes", "2"]) == 1


def test_dados_s02_reais_completos_passam(tmp_path):
    meta = {"origem": "real", "releases_moodle": {"4.5_lts": "4.5.16", "5.3_lts": "5.3.1"}}
    _gravar_s02(tmp_path, meta=meta, axe=True, repeticoes=2, com_cold=True)
    assert vs.validar_diretorio_s02(tmp_path, repeticoes=2, exigir_real=True) == []
    assert vs.main(["--dir", str(tmp_path), "--repeticoes", "2"]) == 0


def test_dados_s02_sem_axe_falha(tmp_path):
    meta = {"origem": "real", "releases_moodle": {"4.5_lts": "4.5.16", "5.3_lts": "5.3.1"}}
    _gravar_s02(tmp_path, meta=meta, axe=False, repeticoes=2)
    problemas = vs.validar_diretorio_s02(tmp_path, repeticoes=2, exigir_real=True)
    assert sum("axe: arquivo ausente" in p for p in problemas) == 8
    assert vs.main(["--dir", str(tmp_path), "--repeticoes", "2"]) == 1


def test_dados_piloto_com_questionario_falham_no_validador_s02(tmp_path):
    amostras = cp.coletar_amostras_simuladas(n_repeticoes=2)
    cp.salvar_dados_piloto(
        amostras,
        tmp_path,
        nome_csv=cs.NOME_CSV_S02,
        nome_json=cs.NOME_JSON_S02,
    )
    problemas = vs.validar_diretorio_s02(tmp_path, repeticoes=2, exigir_real=False)
    assert any("tela desconhecida 'questionario'" in p for p in problemas)


def test_validar_amostras_s02_aceita_5xx_e_504_para_m3():
    """#174: Garante que 500 e 504 são aceitos para M3, mas 404 ou 302 são rejeitados."""
    linhas = [
        {
            "id": "1",
            "versao": "4.5_lts",
            "tela": "login",
            "rota": "/login/index.php",
            "repeticao": "1",
            "cache": "warm",
            "status_http": "500",
            "ttfb_ms": "120.5",
            "tempo_total_ms": "150.0",
            "tamanho_bytes": "512",
        },
        {
            "id": "2",
            "versao": "5.3_lts",
            "tela": "login",
            "rota": "/login/index.php",
            "repeticao": "1",
            "cache": "warm",
            "status_http": "504",
            "ttfb_ms": "60000.0",
            "tempo_total_ms": "60000.0",
            "tamanho_bytes": "0",
        },
    ]
    problemas = vs.validar_amostras_s02(
        colunas=list(cp.COLUNAS_CSV),
        linhas=linhas,
        repeticoes=1,
        telas=(("login", "/login/index.php"),),
    )
    assert problemas == []

    # Se status for 404, deve reprovar
    linhas_com_404 = [dict(linhas[0]), dict(linhas[1])]
    linhas_com_404[0]["status_http"] = "404"
    prob_404 = vs.validar_amostras_s02(
        colunas=list(cp.COLUNAS_CSV),
        linhas=linhas_com_404,
        repeticoes=1,
        telas=(("login", "/login/index.php"),),
    )
    assert any("status_http 404 inválido" in p for p in prob_404)


def test_dados_versionados_s02_sao_validos():
    """Garante que os dados reais versionados em dados/reais/ passam no validador S02."""
    assert (
        vs.validar_diretorio_s02(
            cs.DIR_DADOS_S02,
            repeticoes=80,
            exigir_real=True,
            repeticoes_cold=10,
        )
        == []
    )
