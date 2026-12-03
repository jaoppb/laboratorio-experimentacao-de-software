# Roteiro da Apresentação (10 minutos) — Lab05

**Issue:** `#185` · **Slides:** [slides.md](../apresentacao/slides.md) · **Duração alvo:** 10 min (600 s)  
**Formato:** Defesa técnica com slides Marp, gráficos reais de `figuras/*.png` e divisão equilibrada entre os 3 integrantes.

---

## 1. Divisão de Falas e Cronograma

| Bloco | Tempo | Slides | Responsável | Foco |
|---|---|---|---|---|
| **Bloco 1 — Contexto e Método** | **0:00 – 3:00** (3 min) | Slides 1 a 4 | **Gabriel Assis** | Software (Moodle, 3 critérios), PP, GQM, escalas, hipóteses e 7 categorias |
| **Bloco 2 — Infra, Coleta e Reaproveitamento** | **3:00 – 6:00** (3 min) | Slides 5 a 6 | **João Pedro Peres** | Ambiente Docker, protocolo ABBA, `tentativa_quiz`, ética e reaproveitamento Labs 01–04 |
| **Bloco 3 — Resultados, Impacto e Conclusões** | **6:00 – 10:00** (4 min) | Slides 7 a 11 | **Marcela Campos** | M1–M4, gráficos, ameaças à validade, impacto institucional/global e recomendação |

> **Nota para perguntas da banca:** conforme o enunciado §8, o professor pode direcionar perguntas sobre qualquer parte a qualquer integrante. Todos devem dominar os números-chave (`+32,3%` em `tentativa_quiz`, $\Delta = 1,00$, 0 erros M3, 2 violações `serious` M4) e as limitações de construto/externa.

---

## 2. Roteiro Detalhado por Slide

### Bloco 1 — Gabriel Assis (0:00 – 3:00)

- **Slide 1 — Título (0:00 – 0:20):**  
  Apresentação do grupo e do objetivo: comparar **Moodle 4.5 LTS (`4.5.16`) × Moodle 5.3 LTS (`5.3.1`)** em desempenho de servidor e acessibilidade.
- **Slide 2 — O Software: Moodle (0:20 – 1:15):**  
  Comprovar os 3 critérios com números e fontes:
  - *Real:* LMS open source da Moodle HQ, casos como Nepal Open University.
  - *Em operação:* releases simultâneos em 12/11/2026 (`4.5.16` e `5.3.1`, suporte até 01/10/2029), resposta ativa ao incidente **PHP2SHELL** (out/2026) e casos universitários 2025–2026.
  - *Alto impacto:* ~519M usuários registrados, ~147 mil sites em `stats.moodle.org` (02/12/2026), ~28,6M pulls no `bitnami/moodle`. Enfatizar que o objeto é o software rodando, não repositório GitHub.
- **Slide 3 — Pergunta de Pesquisa, GQM e Hipóteses (1:15 – 2:15):**  
  Ler a PP principal. Explicar os dois caminhos (rodar em Docker + ISO/IEC 25010 / WCAG via `axe-core`). Destacar a tabela GQM, a escala **ordinal** da severidade M4b (onde média numérica é proibida) e a mitigação da **Lei de Goodhart** (separar `warm` e `cold`, usar mediana/IQR/p95).
- **Slide 4 (slide de texto #3) — As 7 Categorias (2:15 – 3:00):**  
  Apresentar a classificação final: aplicada, explicativa/comparativa, quantitativa, experimento de laboratório, transversal, controlado e nível de evidência **moderado** (justificando pela alta validade interna vs. limites externos). Passar a palavra para o João.

### Bloco 2 — João Pedro Peres (3:00 – 6:00)

- **Slide 5 — Infraestrutura, Coleta e Evolução S01 → S02 (3:00 – 4:45):**  
  Explicar o controle experimental: PHP 8.3 e MariaDB 11.4 (menor interseção suportada por 4.5 e 5.3), 2 CPUs e 2 GB de RAM por instância, curso sintético (`maketestcourse.php`) e quiz de 5 questões (`semear_dados.php`), 100% em `localhost` (ética).  
  Destacar o que amadureceu do piloto S01 para a coleta definitiva S02:
  - Correção da ordem fixa para **ABBA determinística** (`#171`);
  - Substituição da entrada do quiz pela tentativa real **`tentativa_quiz`** com descarte após cada repetição (`#172`);
  - Separação de $N = 80$ `warm` (640 reqs) e $N = 10$ `cold` (80 reqs), além de 8 auditorias `axe-core`.
- **Slide 6 — Reaproveitamento dos Labs 01–04 vs. Novo (4:45 – 6:00):**  
  Mostrar a evolução contínua da disciplina:
  - *Lab01:* Kanban no GitHub Projects e rastreabilidade issue/commit.
  - *Lab02:* Desenho de experimento com 2 tratamentos e contrabalanceamento.
  - *Lab03:* Conceito de confiabilidade em operação adaptado para M3 (erros HTTP).
  - *Lab04:* Escolha fundamentada do **Mann-Whitney** (controle de erro tipo I e poder sob caudas pesadas) e dimensionamento $N = 80$.
  - *Novo no Lab05:* Stack Docker, instrumentação `httpx` + `axe-core`, validador automatizado e modelo de impacto. Passar a palavra para a Marcela.

### Bloco 3 — Marcela Campos (6:00 – 10:00)

- **Slide 7 — Resultados M1 e M2 (`warm`, $N = 80$) (6:00 – 7:05):**  
  Apontar no boxplot (`ttfb_warm_boxplot.png`) que o resultado contrariou a hipótese intuitiva de melhora: o **5.3.1 foi mais lento nas 4 telas** ($p_{\text{Holm}} \le 1,3 \cdot 10^{-4}$). Destacar que em `login`, `dashboard` e `curso` a diferença é de apenas +1,78 a +4,61 ms, mas em **`tentativa_quiz`** chega a **+16,50 ms (+32,3%)** com **$\Delta$ de Cliff = 1,00** ($U = 0$).
- **Slide 8 — Efeito, Sensibilidade e `cold` (7:05 – 7:50):**  
  Mostrar `ttfb_razao_medianas.png` e `ttfb_cold_vs_warm.png`. Reforçar que remover a 1ª repetição não altera nenhuma conclusão e que, em regime `cold` ($n = 10$), o TTFB sobe 2,3× a 31,2× (com o 5.3.1 de +8% a +17% acima).
- **Slide 9 — Erros HTTP (M3) e Acessibilidade (M4) (7:50 – 8:25):**  
  M3: 0 falhas em 360 reqs/versão (IC Wilson até 1,06%). M4 (`axe_violacoes_por_regra.png`): igualdade absoluta — 0 violações em 3 telas e as mesmas 2 violações `serious` em `tentativa_quiz`.
- **Slide 10 — Ameaças à Validade e Limitações (8:25 – 9:10):**  
  Focar no essencial: significância estatística ≠ relevância prática; TTFB via `httpx` mede apenas o servidor (sem rede/JS); 1 usuário sintético sem carga concorrente nem plugins; análise caixa-preta (sem *profiling* PHP/SQL em `tentativa_quiz`).
- **Slide 11 — Impacto e Recomendação Final (9:10 – 10:00):**  
  Traduzir para 30.000 alunos: navegação regular soma apenas +0,47 h/dia agregadas (imperceptível ao aluno), enquanto dia de avaliação concentra +1,38 h/dia em `tentativa_quiz`. Fechar com a resposta prática: **migrar para a 5.3 LTS (suporte até 2029) faz sentido operacional, mas exige *profiling* do quiz e homologação com plugins/carga antes da produção.**
