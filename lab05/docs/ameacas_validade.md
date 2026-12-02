# Ameaças à Validade e Gráficos (S02)

**Issue:** #183 · **Papel:** C (Análise e Impacto) · **Responsável:** Marcela Campos  
**Dados:** `dados/reais/` (#181) · **Análise:** [analise_s02.md](analise_s02.md) (#182)  
**Figuras:** `lab05/figuras/` (geradas por `scripts/gerar_graficos_s02.py`)

---

## 1. Gráficos

Gerados com `python scripts/gerar_graficos_s02.py` (requer `matplotlib`, extra `graficos`), só a partir de arquivos versionados e sem sorteios.

| Figura | Mostra | Leitura |
|---|---|---|
| ![TTFB warm](../figuras/ttfb_warm_boxplot.png) `ttfb_warm_boxplot.png` | TTFB `warm` por tela e versão (N = 80 por célula). | O 5.3 fica acima do 4.5 em todas as telas. A dispersão é baixa, e os pontos isolados acima da caixa são as primeiras requisições (§2.2). |
| ![Variação](../figuras/ttfb_razao_medianas.png) `ttfb_razao_medianas.png` | Variação percentual da mediana (5.3 vs 4.5), com Δ de Cliff e IC 95%. | +3% a +13% em três telas e +32% em `tentativa_quiz`. |
| ![Cold vs warm](../figuras/ttfb_cold_vs_warm.png) `ttfb_cold_vs_warm.png` | Mediana do TTFB `cold` (N = 10) e `warm` (N = 80), escala log. | O frio custa de 2,3× a 31× o regime quente, nas duas versões. |
| ![axe](../figuras/axe_violacoes_por_regra.png) `axe_violacoes_por_regra.png` | Nós afetados por regra WCAG violada. | Barras idênticas nas duas versões: sem diferença de acessibilidade. |

## 2. Ameaças à validade

Para cada ameaça, o impacto sobre as conclusões da S02 e o que foi feito.

### 2.1. Validade de conclusão

| Ameaça | Situação | Tratamento |
|---|---|---|
| Violação de pressupostos estatísticos | TTFB é assimétrico e tem cauda; variâncias diferem entre versões. | Testes por postos (Mann-Whitney) e Δ de Cliff, sem supor normalidade ou homocedasticidade. |
| Múltiplas comparações | 4 telas × 2 métricas (M1 e M2). | Ajuste de Holm por métrica sobre as 4 telas. Todas as diferenças de M1 e M2 seguem significativas depois do ajuste. |
| Significância sem relevância prática | Com N = 80 e dispersão baixa (IQR de 1,7 a 6,9 ms), diferenças de 2 a 5 ms ficam "muito significativas". | O efeito é reportado em ms, em % e em Δ de Cliff (não só p). A relevância prática é tratada no #184. |
| Poder de M3 e M4 | Sem nenhum erro HTTP, o IC de Wilson só exclui taxas acima de ~1,06% por versão. Em M4 só há 2 regras com violação, ambas iguais, e o Wilcoxon não é aplicável. | Reportado como "sem diferença observada", não como "equivalência demonstrada". |
| Cold com n = 10 | Poucas repetições por célula. | Só descritivo, sem teste inferencial. |

### 2.2. Validade interna

| Ameaça | Situação | Tratamento |
|---|---|---|
| Ordem das medições | A versão medida primeiro pode ter vantagem ou desvantagem (aquecimento de CPU, cache do SO). | Ordem contrabalanceada ABBA determinística (P13), conferida pelo validador. |
| Efeito da 1ª requisição | Na série `warm`, a repetição 1 de `login`, `dashboard` e `curso` ficou muito acima da mediana (ex.: `login` 457 ms no 4.5 e 500 ms no 5.3, contra ~14 e ~15 ms). | Análise de sensibilidade sem a repetição 1 (`sensibilidade_sem_rep1`): medianas, razões e significância praticamente iguais. A análise principal usa medianas e testes por postos, pouco sensíveis a um ponto. |
| Ruído do host | A coleta rodou em um notebook (Ryzen 7 5825U, 16 threads), com 10 contêineres ociosos de outro projeto ativos. | Declarado no plano de coleta (§8.1). Mitigado por pausa aleatória de 200 a 500 ms, ordem contrabalanceada e 80 repetições. Não há como excluir ruído de fundo. |
| Instrumentação | O runner e o validador foram escritos pelo próprio grupo. | Testes automatizados (pytest) e validação dos dados antes da análise. |
| Estado entre repetições | A tentativa do quiz poderia acumular estado no banco. | Cada tentativa é criada e descartada (`quiz_delete_attempt`) no `finally` (P6). |
| Falha de login (P12) | Recusa intermitente de login no piloto. | Login com retentativas e probe; não recorreu na coleta real (§8.3). |

### 2.3. Validade de construto

| Ameaça | Situação | Tratamento |
|---|---|---|
| TTFB mede só o servidor | Não inclui rede, renderização no navegador nem JavaScript (o 5.x usa mais front-end). | Limite assumido desde o #163/#165. O resultado vale para "tempo de resposta do servidor", não para "velocidade percebida". |
| Cliente HTTP, não navegador | `httpx` não executa JavaScript, então o TTFB não reflete o carregamento real da página. | Mesmo limite. Só o axe-core roda em navegador (Chromium). |
| axe-core é automático | Detecta só uma parte dos problemas WCAG; regras "incompletas" (1 por versão em `tentativa_quiz`) exigem revisão manual. | "0 violações" é lido como "o axe não encontrou", não como "acessível". |
| Telas representativas? | 4 telas; a tentativa do quiz usa um quiz de 5 questões de múltipla escolha. | Telas escolhidas por uso por alunos (#163). Quizzes grandes ou outros tipos de questão podem se comportar de outro jeito. |
| Dados sintéticos | Curso e estudante gerados por script, sem volume real de dados. | Mantém o controle experimental, mas o desempenho em produção depende do volume. |

### 2.4. Validade externa

| Ameaça | Situação | Tratamento |
|---|---|---|
| Uma máquina, um conjunto de contêineres | Resultados para Docker local, 2 CPUs e 2 GB por instância, PHP 8.3, MariaDB 11.4. | Parâmetros fixados e documentados (§2 do plano de coleta) para repetir o estudo. Não há extrapolação para clusters nem para outros bancos. |
| Sem plugins nem tema customizado | Instalações reais têm plugins que mudam desempenho e acessibilidade. | Declarado. A comparação isola o efeito do core. |
| Só 2 versões (4.5.16 e 5.3.1) | Outras versões menores podem diferir. | Releases exatos registrados em `meta.releases_moodle`. |
| Carga de 1 usuário | Sem concorrência. | Decisão de ética e de escopo (sem teste de carga). Efeitos sob carga ficam fora do estudo. |
| Janela única de coleta | Uma sessão de medição, sem repetição em outros dias. | Declarado. A semente e os scripts permitem repetir a coleta. |

## 3. Resumo

- As conclusões de M1 e M2 (5.3 mais lento em TTFB e tempo total) **não dependem** de pressupostos de normalidade, do ajuste por múltiplas telas nem da 1ª requisição.
- Os limites principais são de construto e externos: mede só tempo de servidor, em um host, com dados sintéticos, sem carga.
- M3 e M4 mostram ausência de diferença observada, mas com pouco poder para detectar diferenças pequenas.
