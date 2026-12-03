# FAQ de Preparação para a Banca — Lab05

**Estudo:** Moodle 4.5 LTS (`4.5.16`) × Moodle 5.3 LTS (`5.3.1`) — Desempenho (TTFB, erros HTTP) e Acessibilidade (`axe-core`)  
**Nota:** conforme o enunciado §8, o professor pode direcionar qualquer pergunta a qualquer integrante do trio. Este resumo reúne respostas diretas e objetivas para as perguntas técnicas e metodológicas mais prováveis.

---

### 1. Por que usar Mann-Whitney e $\Delta$ de Cliff em vez de teste *t* e $d$ de Cohen?
- **Dados assimétricos com cauda longa:** tempos de resposta (TTFB) têm distribuição assimétrica à direita e variâncias diferentes entre versões.
- **Evidência do Lab04:** nossas simulações de Monte Carlo no Lab04 mostraram que, sob dados lognormais com cauda pesada, o teste *t* de Welch fica ultraconservador e perde poder, enquanto o **Mann-Whitney** mantém o erro tipo I próximo de $\alpha = 5\%$ com maior poder.
- **Tamanho do efeito compatível:** o **$\Delta$ de Cliff** é não paramétrico, mede a probabilidade de superioridade estocástica ($P(5.3 > 4.5) - P(5.3 < 4.5)$), não assume normalidade e é robusto a outliers.

### 2. Por que aplicar a correção de Holm-Bonferroni?
- Testamos **4 telas** (`login`, `dashboard`, `curso`, `tentativa_quiz`) sobre a mesma coleta. Sem ajuste, a chance de pelo menos um falso positivo na família de testes sobe de 5% para até $1 - (1 - 0{,}05)^4 \approx 18{,}5\%$.
- O ajuste de **Holm** controla a taxa de erro por família ($\text{FWER} \le 0{,}05$) sendo uniformemente mais potente que Bonferroni simples. Mesmo após o ajuste, todas as 4 telas permaneceram significativas ($p_{\text{Holm}} \le 1{,}3 \cdot 10^{-4}$).

### 3. Por que `tentativa_quiz` tem $\Delta$ de Cliff = 1,00 (e $U = 0$)?
- $\Delta = 1{,}00$ significa **separação completa**: **todas** as 80 medições `warm` do Moodle 5.3.1 (mínimo = `63,54 ms`) ficaram estritamente acima do valor máximo das 80 medições do 4.5.16 (máximo = `63,37 ms`).
- Em mediana, a diferença foi de **+16,50 ms (+32,3%)**, de `51,12 ms` para `67,62 ms`. Como o experimento foi caixa-preta, não identificamos a causa interna no código PHP/SQL — recomendamos *profiling* (Xdebug/XHProf) antes de migrar.

### 4. O que significa M4 (`axe-core`) "sem diferença observada"? Dá para dizer que o 5.3 é acessível?
- **Não.** Nas 4 telas, `login`, `dashboard` e `curso` tiveram 0 violações em ambas as versões, e `tentativa_quiz` teve exatamente as mesmas **2 violações `serious`** (`aria-hidden-focus` em 5 nós e `label-content-name-mismatch` em 6 nós), além de 1 regra incompleta.
- Como todas as diferenças pareadas são zero, o teste de **Wilcoxon** não é aplicável e reportamos o resultado de forma **descritiva**. Além disso, o `axe-core` é estritamente automático e não substitui auditoria manual ou testes com leitores de tela.

### 5. Por que separar `warm` e `cold`? E o pico na repetição 1 do `warm`?
- No piloto (P11), misturar a 1ª requisição fria (ex.: `login` ~450 ms) com as requisições quentes (~14 ms) distorcia a média e o p95. Na S02, coletamos **`warm` ($N = 80$)** e **`cold` ($N = 10$, com purga de cache antes de cada requisição)** em arquivos separados.
- Mesmo na série `warm`, a repetição 1 absorveu aquecimento inicial (ex.: `login` 457 ms no 4.5 e 500 ms no 5.3). Fizemos uma **análise de sensibilidade** removendo a repetição 1 ($n = 79$): medianas, razões, $\Delta$ de Cliff e significância permaneceram praticamente idênticos.

### 6. Quais os limites do TTFB? O aluno vai sentir o Moodle 5.3 mais lento?
- **TTFB via `httpx` mede apenas o tempo de resposta do servidor (*core*)** em rede local (`localhost`), sem latência de internet (ISP), sem download de assets e sem execução de JavaScript/renderização no navegador.
- Em navegação regular (`login`, `dashboard`, `curso`), a diferença de +1,78 a +4,61 ms é **imperceptível ao aluno** em rede real. O ponto de atenção é **capacidade de servidor em dias de prova** (`tentativa_quiz`: +16,50 ms por requisição), onde milhares de alunos simultâneos podem pressionar workers PHP-FPM.

### 7. Por que 0 erros em 360 requisições (M3) não prova que a taxa de erro é zero?
- Com $k = 0$ em $n = 360$ requisições por versão, o **IC 95% de Wilson** vai de **`0,00%` a `1,06%`**. Isso significa que o experimento apenas exclui taxas de erro acima de ~1% sob 1 req/s sem concorrência — não prova taxa zero nem estabilidade sob alta carga.

### 8. Como garantiram que a ordem das medições não enviesou o resultado?
- Usamos **contrabalanceamento ABBA determinístico** (`(repeticao - 1 + indice_tela) % 2`), alternando `4.5 → 5.3` e `5.3 → 4.5` em pares consecutivos, com pausa aleatória de 200–500 ms entre requisições. O `validar_s02.py` verifica automaticamente o equilíbrio dos pares.

