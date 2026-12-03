# Estimativa de Impacto no Mundo Real: Moodle 4.5 LTS × 5.3 LTS

**Issue:** #184 · **Papel:** C (Análise e Impacto) · **Responsável:** Marcela Campos  
**Base empírica:** [analise_s02.md](analise_s02.md) (#182) e [analise_s02.json](../dados/reais/analise_s02.json)  
**Referências:** [plano_analise.md](plano_analise.md) §6 (#165), [escolha_software.md](escolha_software.md) (#162/#177) e [ameacas_validade.md](ameacas_validade.md) (#183)

---

## 1. Síntese dos Resultados Reais (S02)

O plano inicial ([plano_analise.md](plano_analise.md) §6.2) simulava um cenário hipotético de *economia* de 50 ms no Moodle 5.3 LTS. Os dados reais coletados em Docker controlado (`Moodle 4.5.16` × `Moodle 5.3.1`, PHP 8.3, MariaDB 11.4, $N = 80$ repetições `warm` por célula) mostraram o **sentido inverso**: o Moodle 5.3.1 apresentou **maior TTFB mediano** nas quatro telas avaliadas.

| Tela | Mediana 4.5.16 (ms) | Mediana 5.3.1 (ms) | Diferença absoluta ($\Delta$) | Variação (%) | $\Delta$ de Cliff [IC 95%] | $p_{\text{Holm}}$ |
|---|---:|---:|---:|---:|---|---:|
| `login` | 13,71 | 15,49 | +1,78 ms | +13,0% | 0,562 grande [0,399; 0,710] | $1,7 \cdot 10^{-9}$ |
| `dashboard` | 64,08 | 66,07 | +1,99 ms | +3,1% | 0,350 médio [0,180; 0,511] | $1,3 \cdot 10^{-4}$ |
| `curso` | 51,48 | 56,09 | +4,61 ms | +9,0% | 0,806 grande [0,686; 0,909] | $4,1 \cdot 10^{-18}$ |
| `tentativa_quiz` | 51,12 | 67,62 | +16,50 ms | +32,3% | 1,000 grande [1,000; 1,000] | $3,8 \cdot 10^{-27}$ |

- **M2 (tempo total `warm`):** acompanhou quase exatamente o TTFB (+1,79 ms a +16,52 ms), sem acrescentar efeito independente em rede local.
- **M3 (erros HTTP 5xx/timeout):** 0 falhas em 360 requisições por versão (IC 95% de Wilson `[0,00%; 1,06%]`, Fisher $p = 1,0$) — **sem impacto observado em confiabilidade**.
- **M4 (acessibilidade `axe-core`):** 0 violações em `login`, `dashboard` e `curso`; as mesmas 2 violações `serious` (`aria-hidden-focus` com 5 nós e `label-content-name-mismatch` com 6 nós) em `tentativa_quiz` nas duas versões — **a migração não corrige nem introduz barreiras detectadas pelo `axe-core`**.

> **Significância estatística vs. relevância prática:** a dispersão `warm` em contêiner local foi muito baixa (IQR entre 1,73 ms e 6,85 ms), o que torna diferenças absolutas pequenas (+1,78 ms a +4,61 ms) altamente significativas do ponto de vista estatístico. Para a estimativa de impacto, separamos as **3 telas de navegação leve** (`login`, `dashboard`, `curso`) da tela crítica **`tentativa_quiz`** (+16,50 ms, $\Delta = 1,00$).

---

## 2. Números Públicos de Adoção do Moodle

Para traduzir o custo adicional medido em escala institucional e global, utilizam-se exclusivamente números públicos de fontes oficiais, com link e data de acesso:

| Indicador Público | Valor Registrado | Fonte Oficial | Data de Acesso |
|---|---|---|---|
| **Sites registrados ativos** | **147.099 sites** | https://stats.moodle.org/ | 02/12/2026 |
| **Usuários registrados** | **518.968.913 usuários** | https://stats.moodle.org/ | 02/12/2026 |
| **Cursos hospedados** | **59.558.675 cursos** | https://stats.moodle.org/ | 02/12/2026 |
| **Matrículas (*Enrolments*)** | **3.689.590.063 matrículas** | https://stats.moodle.org/ | 02/12/2026 |
| **Registro anterior no estudo (S01)** | 147.888 sites, 513.581.641 usuários, 59.374.088 cursos, 237 países | https://stats.moodle.org/ | 19/11/2026 |
| **Marco institucional (> 500M usuários)** | Mais de 500 milhões de usuários em sites registrados | https://moodle.com/news/500-million-users-on-registered-moodle-sites/ | 19/11/2026 |
| **Pulls de imagem containerizada (`bitnami/moodle`)** | **28.602.409 pulls** (203 estrelas no Docker Hub) | https://hub.docker.com/r/bitnami/moodle | 02/12/2026 |
| **Ciclo de suporte da 5.3 LTS** | Suporte de segurança até 01/10/2029 (release 5.3.1 em 12/11/2026) | https://endoflife.date/moodle | 19/11/2026 |
| **Casos institucionais recentes** | Universitas Padjadjaran, Kuwait University, Universidad San Jorge, College of Micronesia-FSM | https://moodle.com/success-stories/ | 02/12/2026 |

**Ressalva oficial das fontes:** conforme [docs.moodle.org/503/en/Usage](https://docs.moodle.org/503/en/Usage) (acesso em 19/11/2026), `stats.moodle.org` contabiliza apenas instalações que optaram pelo registro voluntário; o total real de servidores Moodle em operação no mundo é maior. Além disso, a Moodle HQ não publica imagem Docker única oficial; o contador `bitnami/moodle` representa uma das distribuições containerizadas públicas mais usadas como referência de adoção em contêineres.

---

## 3. Modelo de Projeção de Impacto (Custo Adicional no 5.3.1)

Em vez de aplicar uma média única às quatro telas, o modelo separa o uso em dois perfis operacionais para evitar que a regressão de `tentativa_quiz` (+16,50 ms) seja diluída ou superestimada sobre telas de navegação cotidiana:

1. **Perfil A — Navegação regular diária (sem quiz):** 1 acesso a `login` (+1,78 ms) + 4 acessos a `dashboard` (+1,99 ms cada = +7,96 ms) + 10 acessos a `curso` (+4,61 ms cada = +46,10 ms) = **15 requisições/aluno/dia**, totalizando **+55,84 ms/aluno/dia** (média ponderada de `+3,72 ms/requisição`).
2. **Perfil B — Dia de avaliação (incremento de `tentativa_quiz`):** 10 requisições de `tentativa_quiz` por aluno no dia (ex.: navegação/submissão em questionário) × +16,50 ms = **+165,00 ms/aluno/dia** adicionais exclusivos de quiz (totalizando **+220,84 ms/aluno/dia** quando somados ao Perfil A).

### 3.1. Nível 1: Universidade Típica (30.000 alunos ativos)

Mantendo o porte institucional de referência definido em [plano_analise.md](plano_analise.md) §6.2 (30.000 alunos ativos):

$$\text{Tempo adicional/dia (horas)} = \frac{\Delta_{\text{perfil}} \text{ (ms/aluno/dia)} \times 30.000 \text{ alunos}}{3.600.000 \text{ ms/hora}}$$

| Cenário Institucional (30.000 alunos) | Custo por aluno/dia | Custo agregado/dia | Custo por semestre (100 dias úteis) | Leitura prática |
|---|---:|---:|---:|---|
| **Dia letivo regular (Perfil A)** | +55,84 ms | **+0,47 h/dia** (27,9 min) | **+46,5 horas** de espera/CPU | **Imperceptível ao aluno** (~5,6 s por aluno no semestre inteiro). |
| **Dia de avaliação (só incremento `tentativa_quiz`)** | +165,00 ms | **+1,38 h/dia** (82,5 min) | — | Concentra-se na janela de prova; exige atenção de capacidade PHP-FPM. |
| **Dia de avaliação completo (Perfil A + B)** | +220,84 ms | **+1,84 h/dia** (110,4 min) | — | Em pico de 5.000 alunos simultâneos em 1 hora (10 reqs/aluno), soma **+13,75 min** extras de processamento PHP-FPM naquela hora. |

### 3.2. Nível 2: Ecossistema Global Registrado

Usando a mesma premissa conservadora de [plano_analise.md](plano_analise.md) §6.2 — **2% dos 518.968.913 usuários registrados ativos em um dia típico** (**10.379.378 usuários/dia**):

- **Navegação regular (Perfil A, +55,84 ms/usuário):**
  $$\frac{10.379.378 \times 55,84\text{ ms}}{3.600.000\text{ ms/h}} \approx \mathbf{161,00 \text{ horas/dia}}$$
  de tempo adicional de servidor distribuídas pelos ~147 mil sites registrados.
- **Parcela em avaliação (supondo 10% dos usuários diários realizando 10 requisições de `tentativa_quiz`, isto é, 1.037.938 usuários × +165,00 ms):**
  $$\frac{1.037.938 \times 165,00\text{ ms}}{3.600.000\text{ ms/h}} \approx \mathbf{47,57 \text{ horas/dia}}$$
  adicionais só no fluxo de questionário, totalizando **~208,57 horas/dia** em escala global.

### 3.3. Nota sobre Cache Frio (`cold`, descritivo)

No regime `cold` ($N = 10$ por célula, após purga de cache), o TTFB subiu de **2,3× a 31,2×** em relação ao `warm` nas duas versões, e o Moodle 5.3.1 ficou entre **+8,0% e +17,4%** acima do 4.5.16 (+23,22 ms em `tentativa_quiz` a +57,17 ms em `curso`). Por ter amostra pequena ($n = 10$), esse dado não entra na projeção inferencial principal, mas indica que **ambientes sem OPcache/cache aquecido ou logo após deploys** amplificam a diferença absoluta.

---

## 4. O Que Não É Possível Afirmar (Validade Externa e de Construto)

Em alinhamento com [ameacas_validade.md](ameacas_validade.md) §2.3–2.4:

1. **Velocidade percebida pelo aluno:** o TTFB medido via `httpx` exclui latência de rede (ISP), renderização no navegador e execução de JavaScript — onde mudanças de front-end do Moodle 5.x podem alterar o tempo total percebido em sentido positivo ou negativo.
2. **Comportamento sob concorrência real:** o experimento rodou com **1 usuário sintético** e sem carga concorrente; não é possível extrapolar linearmente os milissegundos extras para cenários de saturação de CPU ou contenção de locks no MariaDB em provas com milhares de acessos simultâneos.
3. **Instalações com plugins e temas customizados:** o ambiente isolou o *core* do Moodle (`4.5.16` vs `5.3.1`) com curso sintético pequeno; plugins de terceiros frequentemente dominam o tempo de resposta em produção.
4. **Custo benefício de segurança e suporte:** a linha 5.3 LTS estende o suporte de segurança até **01/10/2029**, fator operacional que pesa a favor da migração apesar do pequeno acréscimo de TTFB em `warm`.
