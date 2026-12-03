# Lab05 — Experimento em Software Real: Medindo o que Importa em Produção

**Sprint 1:** Proposta do software (Moodle) + Pergunta de pesquisa + GQM e hipóteses + 7 Categorias + Plano de coleta e instrumentação + Plano de análise + Coleta piloto (executada em Moodle real) + Análise do piloto e consolidação da entrega.  
**Sprint 2:** Coleta definitiva real em Docker (`dados/reais/`, N = 80 `warm` + N = 10 `cold` + `axe-core`) + Análise estatística M1–M4 (`analise_s02.md`) + Gráficos e ameaças à validade (`ameacas_validade.md`) + Fechamento de pendências S01 e consolidação (`relatorio_s02.md`).  
**Entrega Final:** Documento final ([relatorio_final.md](relatorio_final.md) / [relatorio_final.html](relatorio_final.html)), apresentação de 10 min ([apresentacao/slides.md](apresentacao/slides.md) / [apresentacao/slides.html](apresentacao/slides.html), roteiro em [docs/apresentacao.md](docs/apresentacao.md)) e guia de preparação para banca ([docs/faq_banca.md](docs/faq_banca.md)).

- **Repositório:** <https://github.com/jaoppb/laboratorio-experimentacao-de-software>
- **GitHub Projects:** <https://github.com/users/jaoppb/projects/3/views/1>
- **Abrir Slides (1 clique no navegador):** [Visualizar Apresentação (slides.html)](https://htmlpreview.github.io/?https://github.com/jaoppb/laboratorio-experimentacao-de-software/blob/main/lab05/apresentacao/slides.html)
- **Abrir Relatório Final (1 clique no navegador):** [Visualizar Relatório Final (relatorio_final.html)](https://htmlpreview.github.io/?https://github.com/jaoppb/laboratorio-experimentacao-de-software/blob/main/lab05/relatorio_final.html)

---

## 1. Visão Geral do Estudo

O **Lab05** tem como objetivo planejar, executar e analisar um experimento em um software real, que esteja em operação hoje em produção e possua alto impacto no mercado e na sociedade.

- **Software Escolhido:** **Moodle** (LMS open source em PHP e banco de dados relacional).
- **Fator Estudado (Tratamentos):** Comparação entre as duas versões estáveis com suporte de longo prazo: **Moodle 4.5 LTS** × **Moodle 5.3 LTS**.
- **Caminho Metodológico Principal:** Rodar o software no ambiente controlado do grupo (contêineres Docker padronizados em PHP 8.3 e MariaDB 11.4 LTS).
- **Caminho Metodológico Secundário:** Avaliação da característica de acessibilidade (ISO/IEC 25010 / WCAG 2.1 via motor `axe-core`).

---

## 2. Pergunta de Pesquisa e GQM

**Pergunta de Pesquisa Principal (PP):**
> *Ao migrar o Moodle da versão 4.5 LTS para a 5.3 LTS, em ambiente controlado e com a mesma configuração, o tempo de resposta das páginas mais usadas por alunos muda? E a quantidade de violações de acessibilidade nessas páginas?*

**Objetivo (Template de Basili):**
> Analisar **o Moodle nas versões 4.5 LTS e 5.3 LTS**  
> com o propósito de **comparar**  
> com respeito a **desempenho (tempo de resposta TTFB e erros) e acessibilidade (WCAG)**  
> do ponto de vista de **quem administra e quem usa o Moodle (instituições e alunos)**  
> no contexto de **um ambiente controlado em contêineres Docker, com dados de curso sintéticos**.

---

## 3. Entregas da Sprint Lab05S01 e Divisão de Tarefas

Cada integrante é responsável por áreas metodológicas e técnicas estruturadas por issues no GitHub Projects:

| Issue | Integrante | Papel | Documento / Artefato |
|---|---|---|---|
| **#162** | Gabriel Assis | Papel A | [docs/escolha_software.md](docs/escolha_software.md) — Evidências dos 3 critérios (Real, Em operação, Alto impacto com +500M de usuários). |
| **#163** | Gabriel Assis | Papel A | [docs/planejamento_pesquisa.md](docs/planejamento_pesquisa.md) — GQM, hipóteses nulas e alternativas, variáveis e classificação nas 7 categorias de pesquisa. |
| **#164** | Marcela Campos | Papel B | [docs/plano_coleta_instrumentacao.md](docs/plano_coleta_instrumentacao.md) — Ambiente Docker, roteiro de coleta, instrumentação HTTP/axe, regras de ética e [scripts/coleta_piloto.py](scripts/coleta_piloto.py). |
| **#165** | Marcela Campos | Papel C | [docs/plano_analise.md](docs/plano_analise.md) — Escalas de métricas, estatística descritiva, teste de Mann-Whitney, tamanho do efeito ($\Delta$ de Cliff), poder estatístico e fórmula de estimativa de impacto. |
| **#166** | Marcela Campos | Papel B | [docs/plano_coleta_instrumentacao.md](docs/plano_coleta_instrumentacao.md) §7 — Coleta piloto em Moodle real (Docker), dados em `dados/piloto/`, validador, auditoria axe-core e registro de problemas e ajustes. |
| **#167** | Marcela Campos | Papel C | [docs/analise_piloto.md](docs/analise_piloto.md) — Análise do piloto (pipeline e suficiência da amostra) e [docs/relatorio_s01.md](docs/relatorio_s01.md) — Índice e estado das entregas da S01. |

### Entregas da Sprint Lab05S02

| Issue | Integrante | Papel | Documento / Artefato |
|---|---|---|---|
| **#171 / #172 / #174 / #181** | Time (Papel B) | Coleta e Instrumentação | [docs/plano_coleta_instrumentacao.md](docs/plano_coleta_instrumentacao.md) §8 — Ordem ABBA, `tentativa_quiz` (5 questões), coleta real em Docker (`dados/reais/`, `scripts/coleta_s02.py`, `scripts/validar_s02.py`, `scripts/auditoria_axe.py --s02`). |
| **#175 / #182** | Marcela Campos | Papel C | [docs/analise_s02.md](docs/analise_s02.md) — Análise estatística real M1–M4 (`scripts/analisar_s02.py`, `dados/reais/analise_s02.json`). |
| **#176 / #183** | Marcela Campos | Papel C | [docs/ameacas_validade.md](docs/ameacas_validade.md) — Gráficos (`scripts/gerar_graficos_s02.py`, `figuras/*.png`) e ameaças à validade da S02. |
| **#177** | Time (Papel A/C) | Consolidação | Fechamento de pendências S01 ([docs/escolha_software.md](docs/escolha_software.md), [docs/planejamento_pesquisa.md](docs/planejamento_pesquisa.md)), revisão preliminar das 7 categorias e [docs/relatorio_s02.md](docs/relatorio_s02.md). |

### Entregas da Sprint Lab05S03

| Issue | Integrante | Papel | Documento / Artefato |
|---|---|---|---|
| **#184** | Marcela Campos | Papel C / Fechamento | [docs/impacto.md](docs/impacto.md) — Estimativa de impacto institucional e global; [docs/conclusoes_limitacoes.md](docs/conclusoes_limitacoes.md) — Conclusões, limitações e revisão final das 7 categorias. |
| **#185 / Entrega Final** | Time | Entrega Final | [relatorio_final.md](relatorio_final.md) e [relatorio_final.html](relatorio_final.html) — Documento final exportado; [apresentacao/slides.md](apresentacao/slides.md), [apresentacao/slides.html](apresentacao/slides.html) e [docs/apresentacao.md](docs/apresentacao.md) — Slides e roteiro de 10 min; [docs/faq_banca.md](docs/faq_banca.md) — FAQ de preparação para a banca; [docs/relatorio_s03.md](docs/relatorio_s03.md) — Consolidação da S03. |

---

## 4. Coleta Piloto

O piloto roda contra duas instâncias reais do Moodle (4.5.16 e 5.3.1) em Docker, com a mesma infraestrutura, e mede TTFB, tempo total, status HTTP e tamanho do corpo nas 4 telas (`login`, `dashboard`, `curso`, `questionario`), mais a auditoria `axe-core`. Os problemas encontrados e os ajustes feitos no plano estão em [docs/plano_coleta_instrumentacao.md](docs/plano_coleta_instrumentacao.md), seção 7.

Reprodução (requer Docker, `git` e Python >= 3.9):

```bash
cd lab05
python3 -m venv .venv && . .venv/bin/activate
# versões mínimas em pyproject.toml (dependências e extras axe/dev)
pip install httpx numpy scipy pytest playwright axe-playwright-python
playwright install chromium

cp docker/.env.example docker/.env     # defina senhas locais
docker/preparar_codigo.sh              # baixa as tags oficiais para docker/codigo/ (ignorado pelo git)
docker compose -f docker/docker-compose.yml --env-file docker/.env up -d
docker/instalar_moodle.sh              # instala as duas instâncias e povoa os dados sintéticos
                                       # (imprime curso_id=2 e quiz_cmid=6, usados nas rotas padrão)

set -a; . docker/.env; set +a          # exporta MOODLE_ALUNO_SENHA
python scripts/coleta_piloto.py
python scripts/auditoria_axe.py
python scripts/validar_piloto.py       # confere completude, consistência e formato
python scripts/analisar_piloto.py      # análise do piloto (#167); não precisa de Docker
pytest                                 # testes dos scripts (sem rede e sem Docker)
```

Saídas versionadas em `dados/piloto/`:
- `amostra_piloto.csv`: 80 requisições com versão, tela, repetição, estado de cache, status, TTFB, tempo total e tamanho.
- `resumo_piloto.json`: mediana, IQR, média, p95, mínimo e máximo por tela e versão, mais `meta` (releases exatos, data, purga de cache).
- `axe/<versao>_<tela>.json`: violações WCAG 2.1 A/AA por tela e versão.
- `analise_piloto.json`: saída de `scripts/analisar_piloto.py` (TTFB `warm` por tela, Δ de Cliff, n necessário, M3 e M4). Resultados em [docs/analise_piloto.md](docs/analise_piloto.md).

Para apagar o ambiente e os volumes: `docker compose -f docker/docker-compose.yml down -v` (apague também `docker/codigo/*/config.php` antes de reinstalar).

`python scripts/coleta_piloto.py --simulado` gera dados sintéticos em `dados/piloto_simulado/` apenas para testar o pipeline sem contêineres; esses dados não são medições.

---

## 5. Coleta e Análise Definitiva (S02)

A coleta definitiva da S02 mede as duas instâncias reais em Docker (`4.5.16` e `5.3.1`) em ordem ABBA determinística, separando o regime `warm` (N = 80 repetições por tela e versão, 640 requisições) e o regime `cold` (N = 10 por tela e versão, 80 requisições com purga de cache antes de cada requisição), incluindo a tela `tentativa_quiz` (5 questões, com descarte da tentativa após cada medição) e auditoria `axe-core`.

Reprodução completa (com os contêineres da seção 4 ativos e `MOODLE_ALUNO_SENHA` exportada):

```bash
cd lab05
# Para gerar gráficos (seção opcional), instale também matplotlib>=3.8 (extra [graficos])
pip install -e ".[axe,dev,graficos]"

python scripts/coleta_s02.py                         # gera dados/reais/amostra_s02.csv, amostra_s02_cold.csv e resumos
python scripts/auditoria_axe.py --s02                # gera dados/reais/axe/<versao>_<tela>.json
python scripts/validar_s02.py --dir dados/reais --repeticoes 80 --repeticoes-cold 10
python scripts/analisar_s02.py                       # grava dados/reais/analise_s02.json
python scripts/gerar_graficos_s02.py                 # grava os 4 gráficos em figuras/
pytest                                               # suíte completa (sem rede e sem Docker)
```

Saídas versionadas da S02 em `dados/reais/` e `figuras/`:
- `dados/reais/amostra_s02.csv` e `resumo_s02.json`: 640 medições `warm` e estatísticas descritivas.
- `dados/reais/amostra_s02_cold.csv` e `resumo_s02_cold.json`: 80 medições `cold` e estatísticas descritivas.
- `dados/reais/axe/<versao>_<tela>.json`: 8 relatórios `axe-core` (WCAG 2.0/2.1 A e AA).
- `dados/reais/analise_s02.json`: resultados inferenciais e de sensibilidade ([docs/analise_s02.md](docs/analise_s02.md)).
- `figuras/*.png`: 4 gráficos reproduzíveis a partir dos dados versionados ([docs/ameacas_validade.md](docs/ameacas_validade.md)).

`python scripts/coleta_s02.py --simulado` gera dados sintéticos em `dados/reais_simulado/` para validar o pipeline sem Docker.

---

## 6. Regras de Ética e Conformidade

Em estrita consonância com o enunciado do laboratório:
1. **Sem teste de carga em terceiros:** todo o tráfego de medição ocorre estritamente em contêineres locais isolados (`localhost`).
2. **Sem dados pessoais:** todos os cursos e usuários são sintéticos (`aluno_teste_1`), gerados pelo utilitário interno do Moodle (`maketestcourse.php`) e por `docker/semear_dados.php`.
3. **Respeito a robôs e termos de uso:** eventuais acessos externos a documentações respeitam o teto de no máximo 1 requisição por segundo e o `robots.txt`.

---

## 7. Estrutura de Pastas

```text
lab05/
├── docs/
│   ├── escolha_software.md              # [#162/#177] Evidências dos 3 critérios
│   ├── planejamento_pesquisa.md         # [#163/#177] GQM, hipóteses, 7 categorias
│   ├── plano_coleta_instrumentacao.md   # [#164/#166/#181] Ambiente, roteiro, ética, piloto e S02
│   ├── plano_analise.md                 # [#165] Métricas, testes, poder e impacto
│   ├── analise_piloto.md                # [#167] Pipeline e suficiência da amostra
│   ├── relatorio_s01.md                 # [#167] Índice e estado das entregas da S01
│   ├── analise_s02.md                   # [#175/#182] Análise estatística real da S02 (M1–M4)
│   ├── ameacas_validade.md              # [#176/#183] Gráficos e ameaças à validade da S02
│   ├── relatorio_s02.md                 # [#177] Índice, resumo e estado da S02
│   ├── impacto.md                       # [#184] Estimativa de impacto no mundo real
│   ├── conclusoes_limitacoes.md         # [#184] Conclusões, 7 categorias finais e limitações
│   ├── apresentacao.md                  # [#185] Roteiro de 10 min e divisão de falas
│   └── relatorio_s03.md                 # [#185] Índice e consolidação da S03
├── apresentacao/
│   └── slides.md                        # [#185] Slides Marp da apresentação final
├── docker/                              # [#166] Ambiente Docker do piloto e S02
│   ├── docker-compose.yml
│   ├── php-moodle.ini
│   ├── preparar_codigo.sh               # baixa as tags oficiais (docker/codigo/ não é versionado)
│   ├── instalar_moodle.sh
│   ├── semear_dados.php
│   └── .env.example
├── scripts/
│   ├── coleta_piloto.py                 # [#164/#166] Medição HTTP/TTFB do piloto (real e --simulado)
│   ├── coleta_s02.py                    # [#172/#174] Medição HTTP/TTFB da S02 com tentativa_quiz (real e --simulado)
│   ├── auditoria_axe.py                 # [#166/#172] Auditoria axe-core (piloto e --s02)
│   ├── validar_piloto.py                # [#166] Validador dos dados do piloto
│   ├── validar_s02.py                   # [#172] Validador dos dados da S02
│   ├── analisar_piloto.py               # [#167] Análise do piloto
│   ├── analisar_s02.py                  # [#175/#182] Análise estatística da S02
│   └── gerar_graficos_s02.py            # [#176/#183] Geração dos gráficos da S02
├── tests/                               # [#166/#167/#172/#175/#183] Testes dos scripts
├── figuras/                             # [#183] Gráficos gerados a partir de dados/reais/
├── dados/
│   ├── piloto/                          # Dados reais do piloto
│   │   ├── amostra_piloto.csv
│   │   ├── resumo_piloto.json
│   │   ├── analise_piloto.json          # [#167]
│   │   └── axe/
│   └── reais/                           # [#181/#182] Dados reais da S02
│       ├── amostra_s02.csv
│       ├── amostra_s02_cold.csv
│       ├── resumo_s02.json
│       ├── resumo_s02_cold.json
│       ├── analise_s02.json
│       └── axe/
├── pyproject.toml                       # Dependências dos scripts
├── enunciado.md                         # Enunciado oficial da disciplina
├── relatorio_final.md                   # [#185] Rascunho do documento final do Lab05
└── README.md                            # Guia central do Lab05
```
