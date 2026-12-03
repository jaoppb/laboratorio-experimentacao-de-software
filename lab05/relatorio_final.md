# Laboratório de Experimentação de Software — Relatório Final

| Campo | Valor |
|---|---|
| **Curso** | Engenharia de Software |
| **Disciplina** | Laboratório de Experimentação de Software |
| **Turno / Período** | Noite / 6º |
| **Professor(a)** | Danilo Maia |
| **Laboratório** | Lab05 — Experimento em Software Real: Medindo o que Importa em Produção |
| **Grupo (trio)** | Marcela Mendes Campos (`@marcelacamposm`) · João Pedro Peres (`@jaoppb`) · Gabriel Assis de Souza (`@GabriAssiss`) |
| **Link do Repositório** | [Repositório GitHub](https://github.com/jaoppb/laboratorio-experimentacao-de-software) |
| **Link do GitHub Projects** | [GitHub Projects (v2)](https://github.com/users/jaoppb/projects/3/views/1) |
| **Data de entrega** | 03/12/2026 |

---

## Resumo

Este estudo avalia empiricamente o impacto da migração entre as duas versões com suporte de longo prazo (LTS) mantidas do **Moodle** — **4.5 LTS (`4.5.16`)** e **5.3 LTS (`5.3.1`)** — sobre o desempenho de servidor (Time To First Byte — TTFB, tempo total e erros HTTP) e a acessibilidade automática (WCAG 2.0/2.1 A e AA via `axe-core`) nas quatro telas mais utilizadas por alunos (`login`, `dashboard`, `curso` e `tentativa_quiz`). O experimento rodou em ambiente controlado com contêineres Docker padronizados (PHP 8.3, MariaDB 11.4 LTS, 2 CPUs e 2 GB de RAM por instância), dados sintéticos e ordem contrabalanceada ABBA determinística, totalizando **$N = 80$ repetições `warm`** por tela e versão (640 requisições), **$N = 10$ repetições `cold`** por tela e versão (80 requisições com purga de cache) e **8 auditorias `axe-core`**.

Os resultados contrariam a expectativa inicial de ganho de desempenho na versão mais recente: o Moodle 5.3.1 apresentou **TTFB mediano maior que o 4.5.16 nas quatro telas** ($p_{\text{Holm}} \le 1,3 \cdot 10^{-4}$ em todas). Em `login` (+1,78 ms; +13,0%), `dashboard` (+1,99 ms; +3,1%) e `curso` (+4,61 ms; +9,0%), a diferença absoluta é pequena em rede real, embora estatisticamente consistente ($\Delta$ de Cliff entre 0,350 e 0,806). Em **`tentativa_quiz`** (questionário com 5 questões de múltipla escolha), a regressão foi expressiva: **+16,50 ms (+32,3%)**, com **$\Delta$ de Cliff = 1,000** ($U = 0$). Não foram observadas diferenças em erros HTTP (0 falhas em 360 requisições por versão; IC 95% de Wilson `[0,00%; 1,06%]`) nem em acessibilidade automática (0 violações em 3 telas; mesmas 2 violações `serious` em `tentativa_quiz` nas duas versões). Projetando os custos para uma universidade de 30.000 alunos, o acréscimo na navegação regular é imperceptível ao aluno (+0,47 h/dia agregadas), mas o fluxo de avaliação concentra +1,38 h/dia adicionais em dias de prova — indicando que a migração para a 5.3 LTS (suportada até 01/10/2029) é viável, desde que precedida de *profiling* do módulo de questionários e validação em ambiente representativo.

---

## 1. O Software Escolhido: Moodle

O objeto de estudo é o **Moodle**, sistema de gerenciamento de aprendizagem (LMS) de código aberto mantido pela Moodle HQ. Em estrita conformidade com o enunciado do Lab05, o foco do estudo é o **software em funcionamento**, não a mineração de seu repositório no GitHub.

| Critério | Evidência Verificada | Fonte e Data de Acesso |
|---|---|---|
| **Real** | Produto oficial, documentação mantida e casos institucionais (ex.: Nepal Open University usando Moodle como LMS oficial de todos os programas acadêmicos). | [moodle.com](https://moodle.com) · [moodle.org](https://moodle.org) · [docs.moodle.org](https://docs.moodle.org) · [Estudo de caso NOU](https://moodle.com/wp-content/uploads/2019/12/NepalOpenUniversity_Casestudy.pdf) (19/11/2026) |
| **Em operação** | Versão atual `5.3.1` (12/11/2026) da linha `5.3 LTS` (suporte de segurança até 01/10/2029); `4.5 LTS` também mantida com release `4.5.16` em 12/11/2026. Resposta ativa a incidentes em produção (ex.: retirada preventiva de sites em 21–22/10/2026 contra RCE **PHP2SHELL** no runtime PHP, CVE-2026-109618/109619). Casos universitários recentes (2025–2026): Universitas Padjadjaran, Kuwait University, Universidad San Jorge, College of Micronesia-FSM. | [endoflife.date/moodle](https://endoflife.date/moodle) (19/11/2026) · [moodle.org/news](https://moodle.org/news) · [moodle.com/success-stories](https://moodle.com/success-stories/) (02/12/2026) |
| **Alto impacto** | **147.099 sites registrados ativos**, **518.968.913 usuários registrados**, **59.558.675 cursos** e **3.689.590.063 matrículas** (registro anterior de 19/11/2026: 147.888 sites, 513.581.641 usuários, 237 países); marco oficial de mais de 500M de usuários; **28.602.409 pulls** na imagem containerizada `bitnami/moodle`. | [stats.moodle.org](https://stats.moodle.org/) (02/12/2026 e 19/11/2026) · [Comunicado >500M](https://moodle.com/news/500-million-users-on-registered-moodle-sites/) (19/11/2026) · [hub.docker.com/r/bitnami/moodle](https://hub.docker.com/r/bitnami/moodle) (02/12/2026) |

**Ressalva oficial das fontes:** conforme [docs.moodle.org/503/en/Usage](https://docs.moodle.org/503/en/Usage), `stats.moodle.org` contabiliza apenas instalações que optaram pelo registro voluntário; o total real de servidores Moodle em operação é maior.

---

## 2. Pergunta de Pesquisa, Caminhos, GQM e Hipóteses

### 2.1. Caminhos Metodológicos (Enunciado §2b)
- **Caminho principal:** rodar o software no ambiente controlado do grupo (contêineres Docker padronizados nas versões `4.5.16` e `5.3.1`).
- **Caminho secundário:** avaliar a qualidade do produto (característica de usabilidade/acessibilidade da **ISO/IEC 25010** / **WCAG 2.0 e 2.1 níveis A e AA** via motor `axe-core`).

### 2.2. Pergunta de Pesquisa
> **PP:** *Ao migrar o Moodle da versão 4.5 LTS para a 5.3 LTS, em ambiente controlado e com a mesma configuração, o tempo de resposta das páginas mais usadas por alunos muda? E a quantidade de violações de acessibilidade nessas páginas?*

Perguntas derivadas:
- **PP1:** O tempo de resposta (TTFB) de `login`, `dashboard`, `curso` e `tentativa_quiz` (questionário com 5 questões de múltipla escolha) difere entre as versões?
- **PP2:** A taxa de erros HTTP (5xx/timeout) sob a mesma carga difere entre as versões?
- **PP3:** O número de violações do `axe-core` nas mesmas telas difere entre as versões?

### 2.3. GQM (Template de Basili) e Teoria de Escalas
> **Objetivo:** Analisar **o Moodle nas versões 4.5 LTS e 5.3 LTS** com o propósito de **comparar** com respeito a **desempenho (TTFB, tempo total e erros HTTP) e acessibilidade (WCAG)** do ponto de vista de **quem administra e quem usa o Moodle (instituições e alunos)** no contexto de **um ambiente controlado em Docker, com dados de curso sintéticos**.

| Pergunta | Métrica | Entidade e Atributo | Escala | Medida | Estatísticas Permitidas |
|---|---|---|---|---|---|
| **Q1** | **M1:** TTFB por página (ms) | Produto, atributo externo | Razão | Direta | Mediana, IQR, percentis, razão (média desaconselhada sob assimetria) |
| **Q2** | **M2:** Tempo total e percentis p50/p95 (ms) | Produto, atributo externo | Razão | Derivada | Comparação pontual, $\Delta\%$, razão |
| **Q3** | **M3:** Taxa de erro HTTP 5xx e timeout (%) | Produto, atributo externo | Razão | Derivada | Proporções, IC de Wilson, teste exato de Fisher |
| **Q4** | **M4a:** Quantidade de violações `axe-core` por tela | Produto, atributo externo (ISO/IEC 25010) | Razão (contagem) | Direta | Contagem, soma, comparação pareada |
| **Q4** | **M4b:** Severidade (`critical`, `serious`, `moderate`, `minor`) | Produto, atributo externo | **Ordinal** | Direta | Frequências, moda, mediana ordinal (**proibido** calcular média numérica) |

**Cuidado de medição (Lei de Goodhart):** medir apenas TTFB médio poderia ser distorcido por cache aquecido. Por isso o protocolo separa explicitamente os regimes `warm` e `cold`, reporta mediana, IQR e p95, e utiliza ordem contrabalanceada ABBA.

### 2.4. Hipóteses
- **$H_{0,1}$ / $H_{1,1}$:** a mediana do TTFB de cada página é igual na 4.5 LTS e na 5.3 LTS vs. as medianas diferem (bicaudal).
- **$H_{0,2}$ / $H_{1,2}$:** a proporção de erros HTTP (5xx/timeout) é igual nas duas versões vs. difere.
- **$H_{0,3}$ / $H_{1,3}$:** o número de violações do `axe-core` é igual nas duas versões vs. difere.

---

## 3. As 7 Categorias da Pesquisa (Revisão Final S03)

Consolidação final baseada em [planejamento_pesquisa.md](docs/planejamento_pesquisa.md) §6 e [conclusoes_limitacoes.md](docs/conclusoes_limitacoes.md) §3:

| Categoria | Classificação Final | Justificativa |
|---|---|---|
| **Natureza** | **Pesquisa aplicada** | Gera evidência empírica direta para uma decisão prática de engenharia: planejar ou mitigar a migração entre duas versões LTS mantidas do Moodle (`4.5.16` e `5.3.1`). |
| **Objetivos** | **Explicativa (comparativa)** | Avalia o efeito causal da mudança de versão (fator manipulado) sobre TTFB, taxa de erros HTTP e violações de acessibilidade em ambiente controlado *(sem isolar a causa interna no código PHP do 5.3.1, registrada como limitação)*. |
| **Abordagem** | **Quantitativa** | Todas as métricas do GQM (M1–M4 e regime `cold`) são numéricas e analisadas com estatística não paramétrica e descritiva. |
| **Procedimentos** | **Experimento (de laboratório)** | O grupo controla o ambiente em contêineres Docker e manipula o fator (versão do Moodle), coletando dados via `httpx` e `axe-core` sem observação passiva em produção. |
| **Tempo** | **Transversal** | A coleta definitiva da S02 ocorreu em uma única janela experimental controlada ($N = 80$ `warm` e $N = 10$ `cold` por célula), sem acompanhamento longitudinal. |
| **Controle** | **Experimento controlado** | Hardware host, PHP 8.3, MariaDB 11.4, limites de 2 CPUs / 2 GB de RAM por instância, dados sintéticos, descarte de quiz e ordem ABBA foram fixados, variando apenas a versão do Moodle. |
| **Nível de evidência** | **Moderado** | Alta validade interna (controle ambiental, ordem ABBA, análise de sensibilidade), porém validade externa e de construto limitadas por 1 usuário sintético sem carga concorrente, dados sintéticos e medição restrita ao servidor (TTFB). |

---

## 4. Reaproveitamento dos Laboratórios Anteriores vs. Novo Desenvolvimento

Em atendimento à seção 4 e seção 8 do enunciado:

| Origem | O que foi reaproveitado no Lab05 | O que foi construído de novo no Lab05 |
|---|---|---|
| **Lab01** | Gestão de tarefas no **GitHub Projects (v2)** como quadro Kanban e rastreabilidade estrita entre issues (`#162`–`#185`) e commits. | Pipeline próprio para software em execução (sem mineração de API do GitHub). |
| **Lab02** | Estrutura de **experimento controlado com dois tratamentos** (`4.5.16` × `5.3.1`), isolamento de variáveis de controle e mitigação de ordem por contrabalanceamento (**ABBA**). | Infraestrutura Docker reproduzível (`docker/docker-compose.yml`, `preparar_codigo.sh`, `instalar_moodle.sh`, `semear_dados.php`) compatibilizando Moodle 4.5 e 5.3 em PHP 8.3 + MariaDB 11.4. |
| **Lab03** | Conceito de **confiabilidade e estabilidade operacional** (adaptação da visão de taxa de falha de mudanças para a métrica **M3** de erros HTTP 5xx/timeout em operação). | Instrumentação HTTP (`coleta_s02.py`, `validar_s02.py`) com separação `warm`/`cold`, descarte automático de tentativas de quiz e auditoria automatizada de acessibilidade (`auditoria_axe.py` com Playwright + `axe-core`). |
| **Lab04** | **Escolha fundamentada do teste $U$ de Mann-Whitney** e justificativa de controle de erro tipo I e poder estatístico (simulações de Monte Carlo do Lab04 mostraram que o teste *t* de Welch fica ultraconservador sob dados lognormais com caudas pesadas, enquanto o Mann-Whitney preserva $\alpha \approx 5\%$ e maior poder), além do dimensionamento para **$N = 80$** por célula. | Análise inferencial dedicada (`analisar_s02.py`) com ajuste de **Holm**, **$\Delta$ de Cliff** com IC 95% bootstrap (10.000 reamostras), IC 95% de **Wilson**, teste exato de **Fisher**, análise de sensibilidade e projeção de impacto em escala institucional/global (`impacto.md`). |

---

## 5. Metodologia, Instrumentação e Execução

1. **Ambiente padronizado:** ambas as versões (`v4.5.16` e `v5.3.1`) rodaram em contêineres Docker (`moodlehq/moodle-php-apache:8.3` com PHP 8.3 e OPcache idêntico + MariaDB 11.4 LTS), limitados a `2.0` CPUs e `2048m` de RAM por instância, na mesma máquina host (Ryzen 7 5825U, 16 threads).
2. **Dados sintéticos e ética:** curso sintético gerado via `maketestcourse.php --size=XS`, usuário `aluno_teste_1` e questionário com 5 questões `multichoice` criados por `docker/semear_dados.php`. Todo o tráfego foi confinado a `localhost`, sem dados pessoais e sem teste de carga em terceiros.
3. **Telas avaliadas:** `login` (`/login/index.php`, sem sessão), `dashboard` (`/my/`), `curso` (`/course/view.php?id=2`) e `tentativa_quiz` (`/mod/quiz/attempt.php?cmid=6`, iniciada por `startattempt.php` e descartada após cada repetição via `quiz_delete_attempt`).
4. **Protocolo de coleta (S01 → S02):** após o piloto (`dados/piloto/`, $N = 10$), o plano foi ajustado para corrigir a ordem fixa (introduzindo ordem **ABBA determinística** no `#171`), separar o regime `cold` do `warm` (P11), substituir a entrada do quiz pela tentativa real com 5 questões (`tentativa_quiz`, `#172`), registrar 5xx/timeouts em vez de abortar (`#174`), e executar a coleta definitiva em `dados/reais/` (`#181`): **$N = 80$ `warm`** + **$N = 10$ `cold`** por tela e versão, com pausa aleatória de 200–500 ms entre requisições.

---

## 6. Resultados e Análise (Dados Reais da S02)

Todos os números abaixo provêm de [analise_s02.json](dados/reais/analise_s02.json) e [analise_s02.md](docs/analise_s02.md).

### 6.1. M1 (TTFB `warm`, $N = 80$ por célula) e M2 (Tempo Total)

| Tela | 4.5.16: Mediana (IQR) | 5.3.1: Mediana (IQR) | Diferença Absoluta | Razão 5.3/4.5 | $\Delta$ de Cliff [IC 95%] | $p_{\text{Holm}}$ |
|---|---:|---:|---:|---:|---|---:|
| `login` | 13,71 ms (1,89) | 15,49 ms (1,73) | +1,78 ms | 1,130 (+13,0%) | 0,562 grande [0,399; 0,710] | $1,7 \cdot 10^{-9}$ |
| `dashboard` | 64,08 ms (4,67) | 66,07 ms (6,85) | +1,99 ms | 1,031 (+3,1%) | 0,350 médio [0,180; 0,511] | $1,3 \cdot 10^{-4}$ |
| `curso` | 51,48 ms (2,81) | 56,09 ms (3,43) | +4,61 ms | 1,090 (+9,0%) | 0,806 grande [0,686; 0,909] | $4,1 \cdot 10^{-18}$ |
| `tentativa_quiz` | 51,12 ms (1,79) | 67,62 ms (4,19) | **+16,50 ms** | **1,323 (+32,3%)** | **1,000 grande [1,000; 1,000]** | **$3,8 \cdot 10^{-27}$** |

- **M2 (Tempo total `warm`):** acompanhou quase exatamente o TTFB (diferenças de +1,79 ms a +16,52 ms; $p_{\text{Holm}} \le 1,6 \cdot 10^{-4}$), não acrescentando efeito independente em rede local.
- **Sensibilidade (sem a repetição 1, $n = 79$):** a exclusão da 1ª requisição (que apresentou picos de aquecimento, como 457,48 ms no 4.5 e 499,59 ms no 5.3 em `login`) manteve medianas, razões e significância praticamente inalteradas ($p_{\text{Holm}} \le 9,6 \cdot 10^{-5}$; $\Delta = 1,00$ em `tentativa_quiz`).

![TTFB warm por tela e versão](figuras/ttfb_warm_boxplot.png)

![Variação percentual da mediana e Delta de Cliff](figuras/ttfb_razao_medianas.png)

### 6.2. Regime `cold` ($N = 10$ por célula, descritivo)

Com purga de cache antes de cada requisição, o TTFB subiu de **2,3× a 31,2×** em relação ao regime `warm` (`login`: 427,72 ms vs. 464,25 ms; `dashboard`: 553,12 ms vs. 597,30 ms; `curso`: 533,05 ms vs. 590,22 ms; `tentativa_quiz`: 133,77 ms vs. 156,99 ms). Em todas as telas, o 5.3.1 ficou entre **+8,0% e +17,4%** acima do 4.5.16.

![Comparação cold vs warm em escala logarítmica](figuras/ttfb_cold_vs_warm.png)

### 6.3. M3 (Erros HTTP 5xx/timeout) e M4 (Acessibilidade `axe-core`)

- **M3 (Erros HTTP):** **0 falhas em 360 requisições por versão** (320 `warm` + 40 `cold`), proporção de 0,00%, IC 95% de Wilson `[0,00%; 1,06%]`, teste exato de Fisher $p = 1,0$. Não rejeita $H_{0,2}$.
- **M4 (Acessibilidade):** **nenhuma diferença observada** entre 4.5.16 e 5.3.1. As telas `login`, `dashboard` e `curso` tiveram **0 violações** em ambas as versões; `tentativa_quiz` apresentou exatamente as mesmas **2 violações `serious`** (`aria-hidden-focus` em 5 nós e `label-content-name-mismatch` em 6 nós), além de 1 regra incompleta (que exige inspeção manual). Como todas as diferenças pareadas são zero, o teste de Wilcoxon não é aplicável e não se rejeita $H_{0,3}$.

![Violações de acessibilidade por regra](figuras/axe_violacoes_por_regra.png)

---

## 7. Ameaças à Validade e Limitações

Síntese detalhada em [ameacas_validade.md](docs/ameacas_validade.md) e [conclusoes_limitacoes.md](docs/conclusoes_limitacoes.md):

| Tipo | Principais Ameaças | Mitigação Aplicada / Limite Declarado |
|---|---|---|
| **Conclusão** | Assimetria e heterocedasticidade; múltiplas comparações; significância estatística com diferença absoluta pequena; baixo poder em M3, M4 e `cold`. | Mann-Whitney + $\Delta$ de Cliff + ajuste de Holm; interpretação separada entre significância e relevância prática; M3/M4 reportados como "sem diferença observada" e `cold` ($n = 10$) apenas descritivo. |
| **Interna** | Ordem de medição; pico da 1ª requisição; ruído de background no host; acúmulo de estado no quiz. | Ordem ABBA determinística; sensibilidade sem repetição 1; pausa aleatória de 200–500 ms e 80 repetições; descarte da tentativa de quiz no `finally`. |
| **Construto** | TTFB via `httpx` mede só servidor (sem rede, JS ou renderização); `axe-core` é estritamente automático; curso e quiz sintéticos (5 questões). | Conclusões restringem-se ao tempo de resposta do servidor (*core*) e às regras automáticas do `axe-core`. |
| **Externa** | Contêiner local único (2 CPUs, 2 GB RAM, 1 usuário sem concorrência, sem plugins/temas, apenas `4.5.16` e `5.3.1`). | Proibição explícita de extrapolar para clusters sob alta concorrência ou instalações com plugins pesados. |

**Limitação técnica adicional:** o experimento atuou como caixa-preta sobre a versão, sem *profiling* interno (Xdebug/XHProf ou contagem de queries SQL) para identificar a causa específica da regressão de +32,3% em `tentativa_quiz`.

---

## 8. Impacto para Instituições e Usuários

A partir das medições reais e dos números públicos de `stats.moodle.org` (02/12/2026), [impacto.md](docs/impacto.md) separa o uso em dois perfis operacionais para evitar diluir a regressão de `tentativa_quiz`:

- **Perfil A — Navegação regular diária (15 reqs/aluno/dia: 1 `login`, 4 `dashboard`, 10 `curso`):** acréscimo de **+55,84 ms/aluno/dia**. Em uma universidade típica de **30.000 alunos ativos**, soma **+0,47 h/dia** (27,9 min/dia) ou **+46,5 h por semestre** (100 dias úteis) — impacto **imperceptível ao aluno** (~5,6 s por aluno no semestre).
- **Perfil B — Dia de avaliação (+10 reqs de `tentativa_quiz`/aluno/dia):** acréscimo exclusivo de **+165,00 ms/aluno/dia** (totalizando +220,84 ms/aluno/dia com o Perfil A). Para 30.000 alunos, representa **+1,38 h/dia** (82,5 min) concentradas na janela de prova; em pico de 5.000 alunos simultâneos em 1 hora, soma **+13,75 min** extras de processamento PHP-FPM naquela hora.
- **Ecossistema global (2% dos 518.968.913 usuários registrados = 10.379.378 usuários/dia):** ~**161,00 h/dia** adicionais na navegação regular e ~**47,57 h/dia** em avaliações (supondo 10% realizando quiz no dia), totalizando ~**208,57 h/dia** distribuídas pelos ~147 mil sites registrados.

**O que não é possível afirmar:** não se pode afirmar que o aluno perceberá lentidão em rede real (onde latência de ISP e JS do navegador dominam), nem prever o comportamento sob saturação de CPU/MariaDB com milhares de usuários simultâneos ou com plugins de terceiros.

---

## 9. Conclusões e Recomendação Prática

1. **O que o estudo mostrou:** em ambiente controlado (host único, sem concorrência), migrar do Moodle 4.5.16 para o 5.3.1 aumentou o TTFB mediano de servidor nas 4 telas, com impacto prático desprezível em navegação leve (+1,78 a +4,61 ms) e regressão concentrada em `tentativa_quiz` (+16,50 ms; +32,3%; $\Delta = 1,00$). Não houve diferença observada em erros HTTP (0/360) nem em acessibilidade automática (`axe-core`). Essa inferência causal vale exclusivamente para o tempo de resposta do servidor (*core*) sob as condições controladas do experimento.
2. **O que isso significa para quem usa:** o ganho operacional e de segurança de migrar para a linha **5.3 LTS** (suporte até 01/10/2029) continua justificando a atualização, mas ela **não deve ser feita às cegas**: recomenda-se *profiling* prévio do fluxo de questionários e testes em ambiente de homologação com plugins reais e carga representativa antes da virada em produção.

---

## 10. Reprodução Completa

Instruções detalhadas em [README.md](README.md#5-coleta-e-análise-definitiva-s02):

```bash
cd lab05
python scripts/validar_s02.py --dir dados/reais --repeticoes 80 --repeticoes-cold 10
python scripts/analisar_s02.py
python scripts/gerar_graficos_s02.py
pytest
```
