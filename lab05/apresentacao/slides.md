---
marp: true
theme: default
paginate: true
---

# Lab05 — Experimento em Software Real
## Moodle 4.5 LTS × Moodle 5.3 LTS: Desempenho e Acessibilidade

- **Disciplina:** Laboratório de Experimentação de Software (6º Período — Noite)
- **Trio:** Gabriel Assis · João Pedro Peres · Marcela Campos
- **Repositório:** `jaoppb/laboratorio-experimentacao-de-software`

---

## 1. O Software: Moodle (Real, em Operação, Alto Impacto)

- **Real:** LMS open source mantido pela Moodle HQ; adotado institucionalmente (ex.: Nepal Open University).
- **Em operação:** Releases simultâneos em `12/11/2026` (`4.5.16` e `5.3.1`, suporte da 5.3 LTS até `01/10/2029`); atuação ativa em produção (incidente **PHP2SHELL** em out/2026); casos universitários 2025–2026.
- **Alto impacto (`stats.moodle.org`, 02/12/2026):**
  - **518.968.913** usuários registrados · **147.099** sites ativos
  - **59.558.675** cursos · **3.689.590.063** matrículas
  - **28.602.409** pulls em `bitnami/moodle`
- *Foco no software em execução (sem mineração de repositório GitHub).*

---

## 2. Pergunta de Pesquisa, GQM e Hipóteses

> **PP:** *Ao migrar o Moodle da versão 4.5 LTS para a 5.3 LTS, em ambiente controlado e com a mesma configuração, o tempo de resposta das páginas mais usadas por alunos muda? E a quantidade de violações de acessibilidade nessas páginas?*

- **Caminho principal:** rodar o software no ambiente do grupo (Docker).
- **Caminho secundário:** qualidade do produto (ISO/IEC 25010 / WCAG 2.0–2.1 A/AA via `axe-core`).
- **Métricas (GQM & Escalas):**
  - **M1 / M2 (Razão):** TTFB e tempo total (`login`, `dashboard`, `curso`, `tentativa_quiz`)
  - **M3 (Razão):** Taxa de erros HTTP (5xx / timeout)
  - **M4 (Razão + Ordinal):** Quantidade de violações `axe-core` e severidade (*critical* a *minor*)
- **Cuidado (Lei de Goodhart):** separação explícita `warm` vs. `cold` + mediana/IQR/p95.

---

## 3. As 7 Categorias da Pesquisa

| Categoria | Classificação |
|---|---|
| **Natureza** | Pesquisa aplicada (decisão de migração LTS) |
| **Objetivos** | Explicativa / comparativa (efeito causal da versão) |
| **Abordagem** | Quantitativa |
| **Procedimentos** | Experimento de laboratório (Docker + `httpx` + `axe-core`) |
| **Tempo** | Transversal (janela única controlada) |
| **Controle** | Experimento controlado (PHP 8.3, MariaDB 11.4, 2 CPUs, 2 GB, ABBA) |
| **Nível de evidência** | Moderado (alta validade interna; limites externos declarados) |

---

## 4. Infraestrutura, Coleta e Protocolo Experimental

- **Ambiente padronizado:** Moodle `4.5.16` × `5.3.1`, PHP `8.3` (OPcache idêntico), MariaDB `11.4`, `2.0` CPUs e `2048m` RAM por instância.
- **Dados sintéticos & Ética:** `maketestcourse.php --size=XS`, `aluno_teste_1` e quiz de 5 questões (`semear_dados.php`); 100% `localhost`, sem dados pessoais.
- **Evolução Piloto (S01) → Definitiva (S02):**
  - Ordem fixa corrigida para **ABBA determinística** (`#171`)
  - Substituição da entrada do quiz por **`tentativa_quiz`** com descarte via CLI (`#172`)
  - Registro de 5xx/timeouts no runner (`#174`) e separação `warm`/`cold`
  - **Volume S02:** $N = 80$ `warm` (640 reqs) + $N = 10$ `cold` (80 reqs) + 8 auditorias `axe-core`

---

## 5. Reaproveitamento dos Labs 01–04 vs. Novo no Lab05

- **Lab01:** Quadro Kanban no GitHub Projects (v2) e rastreabilidade issue → commit.
- **Lab02:** Experimento controlado com 2 tratamentos e contrabalanceamento (ABBA).
- **Lab03:** Conceito de confiabilidade/falhas em operação adaptado para **M3** (5xx/timeout).
- **Lab04:** Escolha do **Mann-Whitney** (controle de erro tipo I e poder sob assimetria lognormal) e dimensionamento **$N = 80$**.
- **Construído de novo:** Stack Docker reprodutível, coleta `httpx` + `axe-core`, validador automatizado, $\Delta$ de Cliff + Holm + Wilson + Fisher e modelo de impacto.

---

## 6. Resultados: Desempenho `warm` (M1 e M2, $N = 80$)

![w:780](../figuras/ttfb_warm_boxplot.png)

- **5.3.1 mais lento nas 4 telas** ($p_{\text{Holm}} \le 1,3 \cdot 10^{-4}$):
  - `login`: 13,71 → 15,49 ms (**+13,0%**, $\Delta = 0,56$)
  - `dashboard`: 64,08 → 66,07 ms (**+3,1%**, $\Delta = 0,35$)
  - `curso`: 51,48 → 56,09 ms (**+9,0%**, $\Delta = 0,81$)
  - **`tentativa_quiz`**: 51,12 → 67,62 ms (**+32,3%**, **$\Delta = 1,00$**, $U = 0$)

---

## 7. Tamanho do Efeito e Regime `cold` ($N = 10$)

![w:460](../figuras/ttfb_razao_medianas.png) ![w:460](../figuras/ttfb_cold_vs_warm.png)

- **Sensibilidade (sem repetição 1):** conclusões idênticas.
- **`cold` (descritivo):** 2,3× a 31,2× mais lento que `warm`; 5.3.1 entre +8,0% e +17,4% acima do 4.5.16.

---

## 8. Erros HTTP (M3) e Acessibilidade (M4)

![w:520](../figuras/axe_violacoes_por_regra.png)

- **M3 (Erros HTTP):** **0 falhas** em 360 reqs/versão (IC 95% Wilson `[0,00%; 1,06%]`, Fisher $p = 1,0$).
- **M4 (`axe-core`):** **nenhuma diferença** — 0 violações em `login`, `dashboard`, `curso`; mesmas **2 violações `serious`** em `tentativa_quiz` (`aria-hidden-focus` = 5 nós; `label-content-name-mismatch` = 6 nós).

---

## 9. Ameaças à Validade e Limitações

- **Conclusão:** baixa dispersão torna +2 ms significativo — separamos significância de relevância prática; baixo poder em M3, M4 e `cold`.
- **Interna:** mitigada com ABBA, pausa 200–500 ms, descarte de quiz no `finally` e análise sem 1ª requisição.
- **Construto:** TTFB via `httpx` mede apenas servidor (sem rede, JS ou renderização); `axe-core` é só automático.
- **Externa:** 1 usuário sintético sem concorrência, sem plugins/temas, 2 CPUs / 2 GB em host único.
- **Limitação:** análise caixa-preta (sem *profiling* PHP/SQL interno da causa em `tentativa_quiz`).

---

## 10. Impacto no Mundo Real (Institucional e Global)

- **Universidade (30.000 alunos ativos):**
  - **Perfil A (navegação regular, 15 reqs/dia):** +55,84 ms/aluno/dia → **+0,47 h/dia** agregadas (**imperceptível ao aluno**, ~5,6 s/semestre).
  - **Perfil B (dia de avaliação, +10 reqs quiz):** +165,00 ms/aluno/dia → **+1,38 h/dia** concentradas na janela de prova (+13,75 min PHP-FPM em pico de 5.000 alunos/hora).
- **Ecossistema global (2% dos ~519M usuários):** ~**161 h/dia** (regular) + ~**47,6 h/dia** (avaliações).

---

## 11. O que NÃO é Possível Afirmar & Recomendação

- **O que NÃO é possível afirmar:**
  - Que o aluno perceberá lentidão em rede real (latência de ISP e JS do navegador dominam).
  - Como as versões se comportam sob **alta concorrência** (saturação de CPU/MariaDB) ou com **plugins/temas de terceiros**.
  - Que o Moodle 5.3.1 é "totalmente acessível" (`axe-core` cobre apenas regras automáticas) ou tem taxa de erro exatamente zero (IC Wilson até 1,06%).
- **Recomendação Prática:** **Migrar para a 5.3 LTS** (suporte de segurança até `01/10/2029`), porém **não às cegas** — realizar *profiling* prévio de `tentativa_quiz` e validação em homologação com plugins e carga reais.
