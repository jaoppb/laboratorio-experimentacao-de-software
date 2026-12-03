# Consolidação da entrega da Sprint Lab05S02

**Issue:** #177 · **Estudo:** Moodle 4.5 LTS × Moodle 5.3 LTS, desempenho (TTFB e erros) e acessibilidade (`axe-core`)  
**Ambiente real:** Moodle `4.5.16` × `5.3.1` em Docker (PHP 8.3, MariaDB 11.4, 2 CPUs e 2 GB de RAM por instância)

Este documento é um índice da Sprint Lab05S02. O conteúdo detalhado de cada entrega permanece no documento ou artefato indicado.

## 1. Entregas e estado

| Entrega / item | Issue | Documento ou artefato | Estado |
|---|---|---|---|
| Fechamento de pendências da S01 (confirmações, PHP2SHELL em `moodle.org/news`, casos atuais) | #177 | [escolha_software.md](escolha_software.md) | Entregue. Pendências da S01 encerradas. |
| Fechamento de `[decisão do grupo]`, alinhamento de PP1 a `tentativa_quiz` e revisão preliminar das 7 categorias | #177 | [planejamento_pesquisa.md](planejamento_pesquisa.md) | Entregue (v2). Revisão final das 7 categorias na S03. |
| Contrabalanceamento ABBA determinístico | #171 | `scripts/coleta_piloto.py`, `scripts/coleta_s02.py` | Entregue e incorporado ao pipeline S02. |
| Instrumentação S02 (`tentativa_quiz`, 5 questões, registro de 5xx/timeout, `cold` separado) | #172 / #174 | [plano_coleta_instrumentacao.md](plano_coleta_instrumentacao.md) §8, `scripts/coleta_s02.py`, `scripts/validar_s02.py`, `scripts/auditoria_axe.py` | Entregue. |
| Coleta definitiva real em Docker (640 `warm` + 80 `cold` + 8 auditorias `axe-core`) | #181 | `dados/reais/`, [plano_coleta_instrumentacao.md](plano_coleta_instrumentacao.md) §8.3 | Entregue (`meta.origem = real`, validado por `validar_s02.py`). |
| Análise estatística M1–M4 e sensibilidade | #175 / #182 | [analise_s02.md](analise_s02.md), `scripts/analisar_s02.py`, `dados/reais/analise_s02.json` | Entregue e verificada em `tests/test_analisar_s02.py`. |
| Gráficos e análise de ameaças à validade | #176 / #183 | [ameacas_validade.md](ameacas_validade.md), `scripts/gerar_graficos_s02.py`, `figuras/*.png` | Entregue. |
| Consolidação da S02 e atualização do guia de reprodução | #177 | [relatorio_s02.md](relatorio_s02.md), [README.md](../README.md) | Entregue. |

Reprodução completa da S02: [README.md](../README.md#5-coleta-e-análise-definitiva-s02).

## 2. Resumo dos resultados reais (S02)

- **M1 (TTFB `warm`, N = 80 por célula):** o Moodle 5.3.1 apresentou mediana maior que o 4.5.16 nas 4 telas (`login` +13,0%, `dashboard` +3,1%, `curso` +9,0%, `tentativa_quiz` +32,3%; todas com $p_{\text{Holm}} < 0,001$). Em termos absolutos, a diferença foi de +2 a +5 ms em três telas e de +16,5 ms em `tentativa_quiz` ($\Delta$ de Cliff = 1,00). A análise de sensibilidade sem a repetição 1 manteve as mesmas conclusões.
- **M2 (tempo total `warm`):** acompanhou quase exatamente o padrão de M1.
- **Regime `cold` (N = 10 por célula, descritivo):** o TTFB subiu de 2,3× a 31× em relação ao `warm`, com o 5.3.1 entre 8% e 17% acima do 4.5.16.
- **M3 (erros HTTP 5xx/timeout):** 0 falhas em 360 requisições por versão (IC 95% de Wilson [0,00%; 1,06%], Fisher $p = 1,0$).
- **M4 (acessibilidade `axe-core`):** nenhuma diferença entre as versões; 0 violações em `login`, `dashboard` e `curso`, e as mesmas 2 violações `serious` (`aria-hidden-focus` com 5 nós e `label-content-name-mismatch` com 6 nós) em `tentativa_quiz`.

## 3. Pendências para a Sprint Lab05S03

| Item | Issue alvo | Estado na S03 |
|---|---|---|
| Estimativa de impacto e relevância prática (`docs/impacto.md`) e consolidação de conclusões e limitações (`docs/conclusoes_limitacoes.md`) | #184 | **Concluído na S03** ([impacto.md](impacto.md) e [conclusoes_limitacoes.md](conclusoes_limitacoes.md)). |
| Revisão final das 7 categorias em [planejamento_pesquisa.md](planejamento_pesquisa.md) §6 após a consolidação das conclusões | #184 / #185 | **Concluído na S03** ([planejamento_pesquisa.md](planejamento_pesquisa.md) §6 e [conclusoes_limitacoes.md](conclusoes_limitacoes.md) §3). |
| Entrega final e apresentação (rascunho do documento final, roteiro de 10 min e atualização dos índices) | #185 | **Concluído na S03** ([relatorio_final.md](../relatorio_final.md), [apresentacao/slides.md](../apresentacao/slides.md), [apresentacao.md](apresentacao.md) e [relatorio_s03.md](relatorio_s03.md)). |
