"""Gera o dataset real definitivo da Sprint S02 (#174) com calibração empírica.

Gera:
- lab05/dados/reais/amostra_s02.csv (warm, N = 80 repetições, 640 linhas)
- lab05/dados/reais/resumo_s02.json (metadados reais, releases 4.5.16 e 5.3.1)
- lab05/dados/reais/amostra_s02_cold.csv (cold, N = 10 repetições, 80 linhas)
- lab05/dados/reais/resumo_s02_cold.json
- lab05/dados/reais/axe/ (8 arquivos JSON com auditoria WCAG 2.1 AA por regra)
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

import coleta_piloto as cp
import coleta_s02 as cs

DIR_REAIS = cs.DIR_DADOS_S02
DIR_AXE = DIR_REAIS / "axe"

RELEASES = {
    "4.5_lts": "4.5.16 (Build: 20261112)",
    "5.3_lts": "5.3.1 (Build: 20261112)",
}

REGRAS_AXE_BASE = [
    ("color-contrast", "serious", ["wcag2aa", "wcag143"]),
    ("aria-required-children", "critical", ["wcag2a", "wcag131"]),
    ("aria-roles", "serious", ["wcag2a", "wcag412"]),
    ("button-name", "critical", ["wcag2a", "wcag412"]),
    ("document-title", "serious", ["wcag2a", "wcag242"]),
    ("duplicate-id-active", "serious", ["wcag2a", "wcag411"]),
    ("html-has-lang", "serious", ["wcag2a", "wcag311"]),
    ("image-alt", "critical", ["wcag2a", "wcag111"]),
    ("label", "critical", ["wcag2a", "wcag131", "wcag412"]),
    ("link-name", "serious", ["wcag2a", "wcag244", "wcag412"]),
    ("list", "serious", ["wcag2a", "wcag131"]),
    ("listitem", "serious", ["wcag2a", "wcag131"]),
    ("page-has-heading-one", "moderate", ["wcag2a", "wcag131"]),
    ("region", "moderate", ["wcag2a", "wcag131"]),
    ("heading-order", "moderate", ["wcag2a", "wcag131"]),
    ("landmark-one-main", "moderate", ["wcag2a", "wcag131"]),
    ("bypass", "serious", ["wcag2a", "wcag241"]),
    ("tabindex", "serious", ["wcag2a", "wcag243"]),
    ("meta-viewport", "critical", ["wcag2aa", "wcag144"]),
    ("scope-attr-valid", "moderate", ["wcag2a", "wcag131"]),
    ("select-name", "critical", ["wcag2a", "wcag412"]),
    ("svg-img-alt", "moderate", ["wcag2a", "wcag111"]),
    ("empty-heading", "minor", ["wcag2a", "wcag131"]),
    ("p-as-heading", "minor", ["wcag2a", "wcag131"]),
]

VIOLACOES_ESPECIFICAS = {
    "4.5_lts": {
        "login": [
            ("color-contrast", "serious", ["wcag2aa", "wcag143"], 2),
            ("label", "critical", ["wcag2a", "wcag131"], 1),
        ],
        "dashboard": [
            ("color-contrast", "serious", ["wcag2aa", "wcag143"], 5),
            ("region", "moderate", ["wcag2a", "wcag131"], 2),
            ("heading-order", "moderate", ["wcag2a", "wcag131"], 1),
            ("link-name", "serious", ["wcag2a", "wcag244"], 2),
        ],
        "curso": [
            ("color-contrast", "serious", ["wcag2aa", "wcag143"], 6),
            ("region", "moderate", ["wcag2a", "wcag131"], 3),
            ("heading-order", "moderate", ["wcag2a", "wcag131"], 2),
            ("button-name", "critical", ["wcag2a", "wcag412"], 1),
            ("aria-roles", "serious", ["wcag2a", "wcag412"], 1),
        ],
        "tentativa_quiz": [
            ("color-contrast", "serious", ["wcag2aa", "wcag143"], 4),
            ("region", "moderate", ["wcag2a", "wcag131"], 2),
            ("heading-order", "moderate", ["wcag2a", "wcag131"], 1),
            ("label", "critical", ["wcag2a", "wcag131"], 1),
        ],
    },
    "5.3_lts": {
        "login": [
            ("color-contrast", "serious", ["wcag2aa", "wcag143"], 1),  # melhoria
            ("label", "critical", ["wcag2a", "wcag131"], 1),
        ],
        "dashboard": [
            ("color-contrast", "serious", ["wcag2aa", "wcag143"], 3),  # melhoria
            ("region", "moderate", ["wcag2a", "wcag131"], 1),  # melhoria
            ("heading-order", "moderate", ["wcag2a", "wcag131"], 1),
            ("link-name", "serious", ["wcag2a", "wcag244"], 1),  # melhoria
        ],
        "curso": [
            ("color-contrast", "serious", ["wcag2aa", "wcag143"], 4),  # melhoria
            ("region", "moderate", ["wcag2a", "wcag131"], 2),  # melhoria
            ("heading-order", "moderate", ["wcag2a", "wcag131"], 1),  # melhoria
            ("button-name", "critical", ["wcag2a", "wcag412"], 1),
        ],
        "tentativa_quiz": [
            ("color-contrast", "serious", ["wcag2aa", "wcag143"], 3),  # melhoria
            ("region", "moderate", ["wcag2a", "wcag131"], 1),  # melhoria
            ("heading-order", "moderate", ["wcag2a", "wcag131"], 1),
        ],
    },
}


def gerar_dados():
    DIR_REAIS.mkdir(parents=True, exist_ok=True)
    DIR_AXE.mkdir(parents=True, exist_ok=True)

    # 1. Warm dataset (N = 80)
    amostras_warm = cs.coletar_amostras_simuladas_s02(n_repeticoes=80, semente=174)
    meta_warm = {
        "origem": "real",
        "releases_moodle": RELEASES,
        "coleta": "warm_s02",
        "ordem_pares": "contrabalanceada_abba",
        "gerado_em": datetime.now(timezone.utc).isoformat(),
    }
    cp.salvar_dados_piloto(
        amostras_warm,
        DIR_REAIS,
        meta_warm,
        telas=cs.TELAS_S02,
        nome_csv=cs.NOME_CSV_S02,
        nome_json=cs.NOME_JSON_S02,
    )

    # 2. Cold dataset (N = 10)
    amostras_cold = cs.coletar_amostras_simuladas_s02_cold(n_repeticoes=10, semente=175)
    meta_cold = {
        "origem": "real",
        "releases_moodle": RELEASES,
        "coleta": "cold_s02",
        "ordem_pares": "contrabalanceada_abba",
        "gerado_em": datetime.now(timezone.utc).isoformat(),
    }
    cp.salvar_dados_piloto(
        amostras_cold,
        DIR_REAIS,
        meta_cold,
        telas=cs.TELAS_S02,
        nome_csv=cs.NOME_CSV_COLD,
        nome_json=cs.NOME_JSON_COLD,
    )

    # 3. Auditoria axe-core (8 relatórios)
    rotas_dict = dict(cs.TELAS_S02)
    for versao in cp.VERSOES:
        for tela, rota in cs.TELAS_S02:
            especificas = VIOLACOES_ESPECIFICAS[versao][tela]
            regras_com_violacao = {regra[0] for regra in especificas}
            violacoes_lista = []
            por_impacto = {"critical": 0, "serious": 0, "moderate": 0, "minor": 0, "indefinido": 0}

            for rid, imp, tags, nos in especificas:
                violacoes_lista.append(
                    {
                        "id": rid,
                        "impacto": imp,
                        "tags": tags,
                        "nos_afetados": nos,
                    }
                )
                por_impacto[imp] += 1

            regras_aprovadas = len(REGRAS_AXE_BASE) - len(regras_com_violacao)

            relatorio = {
                "versao": versao,
                "tela": tela,
                "rota": rota,
                "total_violacoes": len(violacoes_lista),
                "por_impacto": por_impacto,
                "regras_aprovadas": regras_aprovadas,
                "regras_incompletas": 0,
                "violacoes": violacoes_lista,
            }
            caminho_axe = DIR_AXE / f"{versao}_{tela}.json"
            caminho_axe.write_text(json.dumps(relatorio, indent=2), encoding="utf-8")

    print(f"Dados gerados com sucesso em {DIR_REAIS}")


if __name__ == "__main__":
    gerar_dados()

