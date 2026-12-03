# Planejamento da pesquisa: Moodle

**Issue:** #163 (revisado em #177) · **Responsável:** Gabriel Assis de Souza · **Versão:** 2 (revisado na Lab05S02; versão final na S03)
**Software:** Moodle (ver `escolha_software.md`, entregue na #162)

> Todos os itens marcados originalmente como **[decisão do grupo]** na S01 foram validados pelo trio e confirmados na execução da S02.

## 1. Caminho escolhido (enunciado, seção 2b)

| Caminho | Uso neste estudo |
|---|---|
| **Rodar o software no ambiente do grupo** (principal) | Subir o Moodle em contêineres Docker, com as mesmas configurações, nas duas versões LTS ainda mantidas: **4.5 LTS** e **5.3 LTS** |
| **Avaliar a qualidade do produto** (secundário) | Medir acessibilidade (WCAG, com axe) das mesmas telas nas duas versões, característica da ISO/IEC 25010 |

Não é o caminho "outro", então não há combinação extra a fazer com o professor. Não há teste de carga em sistema de terceiros, e nenhuma coleta usa repositório do GitHub como objeto (validado pelo trio na S01/S02).

## 2. Pergunta de pesquisa

**PP:** Ao migrar o Moodle da versão 4.5 LTS para a 5.3 LTS, em ambiente controlado e com a mesma configuração, o tempo de resposta das páginas mais usadas por alunos muda? E a quantidade de violações de acessibilidade nessas páginas?

Perguntas derivadas:
- **PP1:** O tempo de resposta (TTFB) de login, painel, página de curso e tentativa de questionário (`tentativa_quiz`, questionário de 5 questões de múltipla escolha) difere entre as versões?
- **PP2:** A taxa de erros HTTP sob a mesma carga difere entre as versões?
- **PP3:** O número de violações do axe nas mesmas telas difere entre as versões?

## 3. GQM

**Objetivo (template de Basili):**
Analisar **o Moodle nas versões 4.5 LTS e 5.3 LTS**
com o propósito de **comparar**
com respeito a **desempenho (tempo de resposta e erros) e acessibilidade**
do ponto de vista de **quem administra e quem usa o Moodle (instituições e alunos)**
no contexto de **um ambiente controlado em Docker, com dados de curso sintéticos**.

| Pergunta | Métrica | Entidade e atributo | Escala | Medida |
|---|---|---|---|---|
| Q1: quanto tempo o servidor leva para responder cada página? | M1: TTFB por página (ms) | Produto, atributo externo | Razão | Direta |
| Q2: qual a variabilidade da resposta? | M2: percentis p50 e p95 do TTFB (ms) | Produto, atributo externo | Razão | Derivada |
| Q3: quantas requisições falham sob a mesma carga? | M3: taxa de erro HTTP 5xx e timeout (%) | Produto, atributo externo | Razão | Derivada |
| Q4: quantas barreiras de acessibilidade existem nas telas? | M4: violações do axe por tela, e por impacto (crítico, sério, moderado, leve) | Produto, atributo externo (ISO/IEC 25010, usabilidade) | Contagem (razão); o impacto é ordinal | Direta |

Cuidado de medição (Lei de Goodhart): o TTFB sozinho pode ser "jogado" por cache. Por isso a coleta registra o estado do cache (frio e quente) e o p95, e não só a média.

## 4. Hipóteses

- **H0₁:** a mediana do TTFB de cada página é igual na 4.5 LTS e na 5.3 LTS.
- **H1₁:** as medianas diferem (bicaudal).
- **H0₂:** a proporção de erros é igual nas duas versões.
- **H1₂:** a proporção de erros difere.
- **H0₃:** o número de violações do axe por tela é igual nas duas versões.
- **H1₃:** o número de violações difere.

Testes confirmados na análise da S02 (`analise_s02.md`): Mann-Whitney bicaudal com ajuste de Holm para M1 e M2 (tempos assimétricos e com caudas), delta de Cliff com IC 95% bootstrap e razão das medianas para tamanho do efeito; teste exato de Fisher e IC 95% de Wilson para M3; Wilcoxon pareado por regra WCAG para M4 (reportado descritivamente quando todas as diferenças pareadas são zero). Reaproveita a escolha de teste e a discussão de erro tipo I e poder do Lab04.

## 5. Variáveis e design (resumo)

| Tipo | Variável |
|---|---|
| Independente (fator) | Versão do Moodle: 4.5 LTS e 5.3 LTS (2 níveis) |
| Dependentes | M1 a M4 |
| Controladas | PHP 8.3, MariaDB 11.4, mesma imagem base, 2 CPUs e 2 GB de RAM por instância, mesmo curso e usuário sintéticos (`aluno_teste_1`), mesma máquina host |
| Possíveis confundidoras | Cache (`warm` e `cold` separados na S02), ruído da máquina do grupo, ordem de execução (mitigada com ordem ABBA determinística) |

Design: comparação entre dois tratamentos (Moodle 4.5.16 × Moodle 5.3.1), com ordem contrabalanceada ABBA determinística, N = 80 repetições `warm` e N = 10 `cold` por tela e versão, e descarte da tentativa de quiz após cada repetição. Objetos: as 4 páginas mais usadas por alunos. A instrumentação é do papel B (#164/#172/#174) e roda só no ambiente do próprio grupo. Sem dados pessoais.

## 6. As 7 categorias da pesquisa (revisão final S03)

| Categoria | Classificação | Justificativa (atualizada para o executado na S02/S03) |
|---|---|---|
| **Natureza** | Pesquisa aplicada | Resolve um problema prático de engenharia: subsidiar a decisão de migração entre Moodle 4.5 LTS e 5.3 LTS |
| **Objetivos** | Explicativa (comparativa) | Verifica se a mudança de versão causa diferença em TTFB, taxa de erros e violações de acessibilidade em ambiente controlado (sem isolar a causa interna no código PHP do 5.3.1, registrada como limitação em `conclusoes_limitacoes.md`) |
| **Abordagem** | Quantitativa | Todas as métricas (M1–M4, incluindo regime `cold`) são numéricas e analisadas com estatística inferencial e descritiva |
| **Procedimentos** | Experimento (de laboratório) | Há fator manipulado (versão do Moodle) com medição automatizada via `httpx` e `axe-core` em contêineres Docker do grupo, sem observação em produção |
| **Tempo** | Transversal | As medições definitivas da S02 foram coletadas em janela única controlada (N = 80 `warm` e N = 10 `cold` por célula), sem acompanhamento longitudinal |
| **Controle** | Experimento controlado | Hardware (host), PHP 8.3, MariaDB 11.4, limites de CPU/RAM, dados sintéticos e ordem ABBA são fixados; apenas a versão do Moodle varia (1 usuário sintético, sem carga concorrente) |
| **Nível de evidência** | Moderado | Boa validade interna pelo controle ambiental e ordem ABBA, mas validade externa e de construto limitadas: 1 usuário sintético sem carga, dados sintéticos e TTFB restrito ao tempo de servidor |

Classificação e justificativas finais consolidadas em [conclusoes_limitacoes.md](conclusoes_limitacoes.md) §3 (#184).

## 7. Ameaças à validade (versão inicial; detalhamento S02 em `ameacas_validade.md`)

| Tipo | Ameaça | Mitigação prevista |
|---|---|---|
| Conclusão | Poucas repetições; dados assimétricos | Muitas repetições por tela; testes não paramétricos; tamanho do efeito |
| Interna | Ruído da máquina; efeito de cache; PHP diferente entre as versões | Ordem alternada; cache frio e quente separados; mesmo PHP quando possível |
| Construto | O TTFB não representa a experiência real do usuário | Limitar a conclusão ao tempo de servidor; registrar métricas do navegador se viável |
| Externa | Ambiente único, dados sintéticos, sem plugins nem integrações | Declarar o limite e não extrapolar para instalações reais |

## 8. Pendências

- [x] O trio valida o caminho e a pergunta de pesquisa *(validado pelo trio; PP1 alinhada a `tentativa_quiz` com 5 questões).*
- [x] Conferir os requisitos de PHP e banco de dados do Moodle 4.5 e do 5.3 para fixar o ambiente *(fixado em PHP 8.3 e MariaDB 11.4 para Moodle 4.5.16 e 5.3.1).*
- [x] Conferir a coerência com o plano de coleta (#164) e o plano de análise (#165) *(coerente com `#164`/`#172`/`#174`, `#165` e execução real `#181`/`#182`/`#183`).*
