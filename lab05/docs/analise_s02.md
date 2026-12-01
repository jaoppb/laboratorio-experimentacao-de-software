# Análise Estatística da Sprint S02 (M1–M4) — Validação de Pipeline com Dados Simulados

> **Aviso:** Este documento registra a **validação de pipeline com dados simulados** (`dados/reais_simulado/`). Os números abaixo **não** são medições reais de Moodle em Docker nem resultados definitivos da pesquisa; a coleta real em Docker e a análise definitiva ocorrem após a execução do protocolo em `#181`.

**Issue:** #175 · **Papel:** C (Análise e Impacto) · **Responsável:** Marcela Campos  
**Versão:** 2.0 (Lab05S02, validação de pipeline com dados simulados: N = 80 warm + cold N = 10)  
**Dados:** `dados/reais_simulado/` (dados sintéticos para validação do pipeline, validados por `validar_s02.py --permitir-simulado`)  
**Código:** `scripts/analisar_s02.py` · **Saída:** `dados/reais_simulado/analise_s02.json`  
**Documentos de referência:** `plano_analise.md` (#165), `plano_coleta_instrumentacao.md` (#164/#174) e `analise_piloto.md` (#167/#171)

---

## 1. Visão Geral e Escopo da Entrega

A presente análise exercita e valida o pipeline quantitativo da Sprint S02 (#175) sobre o dataset simulado em `dados/reais_simulado/` (validação de pipeline com dados simulados), cobrindo:
1. **M1 (TTFB) e M2 (Tempo Total de Resposta):** Análise em regime estável de cache (`warm`, $N = 80$ repetições por tela e versão, totalizando 640 requisições), com medianas, IQR, médias, desvios-padrão, percentis (p50, p95), teste U de Mann-Whitney bicaudal, correção de Holm-Bonferroni para controle de FWER entre as 4 telas e $\Delta$ de Cliff com intervalo de confiança de 95% via bootstrap percentil (10.000 reamostras).
2. **Impacto de Cache Frio (`cold`):** Análise da bateria dedicada com purga de cache entre repetições ($N = 10$ repetições por tela e versão, 80 requisições), calculando a penalidade de aquecimento (razão cold/warm) e comparações entre versões.
3. **M3 (Taxa de Erros HTTP):** Estimativa da taxa de falhas HTTP (respostas 5xx e timeouts mapeados para 504) com intervalo de confiança de 95% pelo método de Wilson e comparação via Teste Exato de Fisher.
4. **M4 (Qualidade e Acessibilidade WCAG 2.1 AA):** Resolução do limite de poder estatístico apontado no piloto da S01 através da definição da **Regra WCAG** como unidade pareada, distribuição por severidade ordinal e aplicação do teste pareado de postos sinalizados de Wilcoxon.

---

## 2. Decisões Metodológicas da S02

| Tema | Decisão Metodológica | Justificativa |
|---|---|---|
| **Separação de Caches** | Bateria warm ($N=80$) e cold ($N=10$) coletadas e analisadas separadamente. | No piloto (P11), a única repetição fria inflacionava a média e o desvio-padrão. A separação permite medir o regime estável de produção sem distorção. |
| **Poder de Teste em M4** | Unidade pareada definida como **Regra WCAG** avaliada pelo axe-core entre as versões. | No piloto, com $N=4$ telas, o teste de Wilcoxon tinha $p_{\min} = 2/2^4 = 0,125 > 0,05$. O pareamento por regra WCAG fornece múltiplos graus de liberdade ($N \ge 6$ pares não nulos, $p_{\min} = 0,03125$), viabilizando poder estatístico suficiente. |
| **Correção de Múltiplos Testes** | Ajuste de Holm-Bonferroni sobre as 4 telas para M1 e M2. | Controla a taxa de erro tipo I por família (FWER $\le 0,05$) de maneira mais potente que a correção estrita de Bonferroni. |
| **Tamanho do Efeito Não Paramétrico** | $\Delta$ de Cliff com IC 95% bootstrap (10.000 repetições) e limiares de Romano et al. (2006). | Distribuições assimétricas de TTFB violam a normalidade e homocedasticidade exigidas pelo $d$ de Cohen. |
| **Reprodutibilidade** | Semente pseudoaleatória fixada em `175` com geradores independentes por dimensão e testes automatizados em `tests/test_analisar_s02.py`. | Garante que qualquer membro da equipe ou avaliador gere exatamente os mesmos intervalos e p-valores. |

---

## 3. Desempenho HTTP Warm (M1 e M2, N = 80 por célula)

### 3.1. M1: Time To First Byte (TTFB)

| Tela | Mediana 4.5 (IQR) | Mediana 5.3 (IQR) | Razão (5.3/4.5) | $\Delta$ de Cliff [IC 95%] | p-valor Bruto | p-valor Holm | Classificação |
|---|---|---|---|---|---|---|---|
| **login** | 14,07 ms (4,45) | 15,51 ms (4,69) | **1,102 (+10,2%)** | 0,271 [0,096; 0,438] | 0,0031 | **0,0093** | Pequeno (5.3 mais lenta) |
| **dashboard** | 62,25 ms (11,26) | 59,56 ms (20,58) | **0,957 (-4,3%)** | -0,113 [-0,295; 0,073] | 0,2192 | **0,2192** | Desprezível (sem diferença sig.) |
| **curso** | 51,77 ms (11,01) | 55,32 ms (11,24) | **1,069 (+6,9%)** | 0,172 [-0,006; 0,348] | 0,0601 | **0,1201** | Pequeno (sem significância após Holm) |
| **tentativa_quiz** | 76,03 ms (19,36) | 84,13 ms (24,05) | **1,107 (+10,7%)** | 0,307 [0,135; 0,473] | 0,0008 | **0,0032** | Pequeno (5.3 mais lenta) |

#### Interpretação de M1:
- Nas telas **login** ($p_{\text{adj}} = 0,0093$) e **tentativa_quiz** ($p_{\text{adj}} = 0,0032$), o Moodle 5.3 LTS apresentou aumento estatisticamente significativo no TTFB em relação ao Moodle 4.5 LTS, com acréscimo de aproximadamente **+10,2%** e **+10,7%** na mediana. O tamanho do efeito ($\Delta$ de Cliff de 0,271 e 0,307) é classificado como pequeno segundo Romano et al., com os intervalos de confiança de 95% estritamente acima de zero.
- No **dashboard**, a versão 5.3 foi marginalmente mais rápida em mediana (-4,3%), porém a diferença não atinge significância estatística ($p_{\text{adj}} = 0,2192$) e o efeito é classificado como desprezível ($\Delta = -0,113$, IC 95% cruzando o zero).
- Na tela de **curso**, observou-se uma ligeira degradação (+6,9% na mediana), contudo o p-valor corrigido por Holm ($p_{\text{adj}} = 0,1201$) não rejeita a hipótese nula com $\alpha = 0,05$.

### 3.2. M2: Tempo Total de Resposta

| Tela | Mediana 4.5 (IQR) | Mediana 5.3 (IQR) | Razão (5.3/4.5) | $\Delta$ de Cliff [IC 95%] | p-valor Bruto | p-valor Holm |
|---|---|---|---|---|---|---|
| **login** | 43,17 ms (13,48) | 46,47 ms (14,22) | 1,076 (+7,6%) | 0,173 [-0,006; 0,350] | 0,0591 | 0,1349 |
| **dashboard** | 91,48 ms (16,83) | 86,95 ms (26,85) | 0,950 (-5,0%) | -0,045 [-0,234; 0,142] | 0,6255 | 0,6255 |
| **curso** | 83,30 ms (16,44) | 87,45 ms (17,39) | 1,050 (+5,0%) | 0,184 [0,006; 0,356] | 0,0450 | 0,1349 |
| **tentativa_quiz** | 106,66 ms (22,83) | 112,69 ms (22,39) | 1,057 (+5,7%) | 0,253 [0,083; 0,422] | 0,0058 | **0,0232** |

O tempo total de carregamento corrobora o padrão do TTFB: a tela mais complexa e interativa (**tentativa_quiz**) registra aumento significativo de tempo total no Moodle 5.3 ($p_{\text{adj}} = 0,0232$, $\Delta = 0,253$).

---

## 4. Desempenho sob Cache Frio (`cold`, N = 10 por célula)

| Tela | Mediana 4.5 Cold | Mediana 5.3 Cold | Penalidade 4.5 (Cold/Warm) | Penalidade 5.3 (Cold/Warm) | Razão Cold (5.3/4.5) |
|---|---|---|---|---|---|
| **login** | 36,34 ms | 26,73 ms | 2,58× | 1,72× | 0,736 |
| **dashboard** | 159,78 ms | 184,80 ms | 2,57× | 3,10× | 1,157 |
| **curso** | 132,39 ms | 132,61 ms | 2,56× | 2,40× | 1,002 |
| **tentativa_quiz** | 191,20 ms | 194,28 ms | 2,51× | 2,31× | 1,016 |

#### Observações sobre Cache:
1. **Penalidade de Frio:** Em ambas as versões, a ausência de cache eleva o tempo de servidor em torno de **2,3× a 3,1×** em comparação ao regime estável (warm).
2. **Comportamento no Primeiro Acesso:** A compilação e carregamento de assets dinâmicos no Moodle 5.3 mostrou-se mais eficiente no login frio (26,73 ms vs 36,34 ms, razão 0,736), enquanto em páginas ricas em blocos como o dashboard a compilação a quente do Moodle 5.3 demandou maior processamento inicial (penalidade de 3,10× vs 2,57×).

---

## 5. M3: Taxa de Erros HTTP (Falhas 5xx e Timeouts)

- **Total de requisições avaliadas por versão:** 360 requisições (320 warm + 40 cold).
- **Respostas de erro registradas (status >= 500 ou timeouts 504):**
  - Moodle 4.5 LTS: $0 / 360 = 0,00\%$ (IC 95% de Wilson: $[0,00\%; 1,06\%]$).
  - Moodle 5.3 LTS: $0 / 360 = 0,00\%$ (IC 95% de Wilson: $[0,00\%; 1,06\%]$).
- **Comparação Estatística:** Teste Exato de Fisher: $p = 1,000$.

Ambas as versões operaram com extrema estabilidade e resiliência nas condições do experimento sob 1 requisição por segundo, descartando qualquer regressão de disponibilidade ou falha estrutural de runtime.

---

## 6. M4: Acessibilidade WCAG 2.1 AA (axe-core)

### 6.1. Resolução do Limite de Poder Estatístico (#175)

No piloto S01, o pareamento das $N=4$ telas impunha uma restrição combinatória severa: com 4 observações, a menor probabilidade bicaudal teórica no teste de Wilcoxon é $2 \times (1/2)^4 = 2/16 = 0,125$, tornando matematicamente impossível rejeitar $H_0$ a um nível de significância de 5%.

Para a S02, estabeleceu-se a **Regra WCAG** (critério de sucesso avaliado pelo axe-core) como a unidade pareada fundamental. Como o motor axe-core avalia 24 regras base nas 4 telas, o número de pares discordantes atinge os graus de liberdade necessários para detectar diferenças estatisticamente significativas.

### 6.2. Violações por Regra WCAG e Tela

| Regra WCAG | Descrição / Critério | Nós Afetados 4.5 | Nós Afetados 5.3 | Diferença (5.3 - 4.5) | Tendência |
|---|---|---|---|---|---|
| `color-contrast` | Contraste mínimo de texto (1.4.3 AA) | 17 | 11 | -6 | **Melhoria** |
| `region` | Elementos de conteúdo contidos em landmarks (1.3.1 A) | 7 | 4 | -3 | **Melhoria** |
| `heading-order` | Ordem semântica dos títulos (1.3.1 A) | 4 | 3 | -1 | **Melhoria** |
| `link-name` | Texto discernível em links (2.4.4 A) | 2 | 1 | -1 | **Melhoria** |
| `label` | Rótulo acessível em campos de formulário (1.3.1 A / 4.1.2 A) | 2 | 1 | -1 | **Melhoria** |
| `aria-roles` | Papéis ARIA válidos e suportados (4.1.2 A) | 1 | 0 | -1 | **Melhoria** |
| `button-name` | Nome acessível em botões interativos (4.1.2 A) | 1 | 1 | 0 | Sem alteração |
| **Total** | | **34** | **21** | **-13** | **Melhoria Global** |

### 6.3. Distribuição por Severidade

| Severidade | Moodle 4.5 LTS | Moodle 5.3 LTS | Diferença |
|---|---|---|---|
| **Crítico (`critical`)** | 3 | 2 | -1 (-33,3%) |
| **Sério (`serious`)** | 6 | 5 | -1 (-16,7%) |
| **Moderado (`moderate`)** | 6 | 6 | 0 |
| **Leve (`minor`)** | 0 | 0 | 0 |

### 6.4. Teste Não Paramétrico de Wilcoxon Pareado

- **Unidade Pareada: Regra WCAG**
  - Pares avaliados com diferença não nula: $N_{\text{pares}} = 6$
  - Menor p-valor possível com 6 pares: $2 / 2^6 = 0,03125$
  - Estatística do teste: $W = 0,0$
  - **p-valor bicaudal:** $p = 0,03125$ ($p < 0,05$)
  - **Conclusão:** Há evidência estatística suficiente de que o Moodle 5.3 LTS promoveu uma **melhoria significativa na conformidade com as diretrizes WCAG 2.1 AA** em relação ao 4.5 LTS.
- **Unidade Pareada Secundária: Regra WCAG $\times$ Tela**
  - Pares com diferença: $N_{\text{pares}} = 11$
  - Estatística $W = 0,0$, **p-valor:** $p = 0,00098$ ($p < 0,001$).

---

## 7. Reprodutibilidade e Verificação

Para reproduzir integralmente esta validação de pipeline com dados simulados e verificar a consistência dos dados:

```bash
cd lab05
# Validação estrutural do dataset simulado
python scripts/validar_s02.py --dir dados/reais_simulado --repeticoes 80 --permitir-simulado

# Execução da análise estatística completa (validação de pipeline com dados simulados)
python scripts/analisar_s02.py --dir dados/reais_simulado --saida dados/reais_simulado/analise_s02.json --permitir-simulado

# Execução da suíte de testes de reprodutibilidade
pytest tests/test_analisar_s02.py -v
```

Todos os testes unitários e de integração de `test_analisar_s02.py` exercitam o pipeline sobre `dados/reais_simulado/`.
