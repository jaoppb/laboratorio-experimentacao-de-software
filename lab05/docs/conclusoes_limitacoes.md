# Conclusões, Revisão das 7 Categorias e Limitações: Moodle 4.5 LTS × 5.3 LTS

**Issue:** #184 · **Papel:** C (Análise e Impacto) e fechamento metodológico · **Responsável:** Marcela Campos  
**Base empírica:** [analise_s02.md](analise_s02.md) (#182), [analise_s02.json](../dados/reais/analise_s02.json) e [impacto.md](impacto.md) (#184)  
**Referências:** [planejamento_pesquisa.md](planejamento_pesquisa.md) (#163/#177) e [ameacas_validade.md](ameacas_validade.md) (#183)

---

## 1. Resposta à Pergunta de Pesquisa e Decisão de Migração

**PP:** *Ao migrar o Moodle da versão 4.5 LTS para a 5.3 LTS, em ambiente controlado e com a mesma configuração, o tempo de resposta das páginas mais usadas por alunos muda? E a quantidade de violações de acessibilidade nessas páginas?*

1. **PP1 — Tempo de resposta (TTFB `warm`):** **Sim, muda.** O Moodle 5.3.1 apresentou TTFB mediano maior que o 4.5.16 nas 4 telas avaliadas ($p_{\text{Holm}} < 0,001$ em todas). Em `login` (+1,78 ms; +13,0%), `dashboard` (+1,99 ms; +3,1%) e `curso` (+4,61 ms; +9,0%), o acréscimo absoluto é pequeno em rede real, embora estatisticamente consistente ($\Delta$ de Cliff de 0,350 a 0,806). Em `tentativa_quiz`, porém, a regressão foi expressiva: **+16,50 ms (+32,3%)**, com $\Delta$ de Cliff = **1,000** ($U = 0$: todas as 80 medições do 5.3.1 ficaram acima das 80 do 4.5.16). A análise de sensibilidade sem a repetição 1 confirmou integralmente esse padrão.
2. **PP2 — Taxa de erros HTTP (5xx/timeout):** **Nenhuma diferença observada.** Foram registradas 0 falhas em 360 requisições por versão (IC 95% de Wilson `[0,00%; 1,06%]`, Fisher $p = 1,0$).
3. **PP3 — Acessibilidade (`axe-core`, WCAG 2.0/2.1 A e AA):** **Nenhuma diferença observada.** As telas `login`, `dashboard` e `curso` tiveram 0 violações em ambas as versões; `tentativa_quiz` apresentou exatamente as mesmas 2 violações `serious` (`aria-hidden-focus` em 5 nós e `label-content-name-mismatch` em 6 nós) tanto no 4.5.16 quanto no 5.3.1.

**Recomendação prática sobre a migração (4.5 LTS → 5.3 LTS):**  
O custo adicional isolado de servidor nas telas de navegação geral (+1,78 a +4,61 ms) **não inviabiliza a migração**, especialmente considerando que a linha 5.3 LTS estende o suporte de segurança até **01/10/2029** ([endoflife.date/moodle](https://endoflife.date/moodle)). Contudo, a migração **não deve ser feita às cegas**: exige *profiling* específico do fluxo de questionários (`tentativa_quiz`, +32,3%) antes da virada em produção e validação prévia em ambiente representativo (com latência de rede, execução de JavaScript no navegador e os plugins reais da instituição).

---

## 2. Resultado das Hipóteses

| Hipótese | Métrica | Resultado do Teste | Decisão | Interpretação |
|---|---|---|---|---|
| **$H_{0,1}$ vs $H_{1,1}$** (TTFB mediano igual vs diferente) | M1 (e M2 como confirmação) | Mann-Whitney bicaudal com Holm ($N = 80$/célula): $p_{\text{Holm}} \le 1,3 \cdot 10^{-4}$ nas 4 telas | **Rejeita $H_{0,1}$ (aceita $H_{1,1}$)** | Há diferença estatisticamente significativa nas 4 telas, **no sentido de regressão** (5.3.1 mais lento que 4.5.16). |
| **$H_{0,2}$ vs $H_{1,2}$** (proporção de erros igual vs diferente) | M3 (5xx/timeout) | 0/360 vs 0/360; Fisher exato $p = 1,0$; IC 95% Wilson `[0,00%; 1,06%]` | **Não rejeita $H_{0,2}$** | **Sem diferença observada**; o estudo não comprova equivalência para taxas abaixo de ~1,06%. |
| **$H_{0,3}$ vs $H_{1,3}$** (violações axe iguais vs diferentes) | M4 (`axe-core`) | 0 vs 0 em 3 telas; 2 vs 2 (`serious`, 5 e 6 nós) em `tentativa_quiz`; Wilcoxon não aplicável | **Não rejeita $H_{0,3}$** | **Sem diferença observada** nas regras detectáveis automaticamente pelo `axe-core`. |

---

## 3. Revisão Final e Justificativa das 7 Categorias da Pesquisa

Mantêm-se as 7 classificações definidas em [planejamento_pesquisa.md](planejamento_pesquisa.md) §6, agora com justificativa fechada sobre os resultados reais da S02:

| Categoria | Classificação Final | Justificativa Final |
|---|---|---|
| **Natureza** | **Pesquisa aplicada** | Gera evidência empírica direta para uma decisão prática de engenharia: planejar ou mitigar a migração entre duas versões LTS mantidas do Moodle (4.5.16 e 5.3.1). |
| **Objetivos** | **Explicativa (comparativa)** | Avalia o efeito causal da mudança de versão do Moodle (fator manipulado) sobre TTFB, taxa de erros HTTP e violações de acessibilidade em ambiente controlado. *(O não isolamento da causa interna no código PHP do Moodle 5.3.1 é registrado como limitação na §4.)* |
| **Abordagem** | **Quantitativa** | Todas as métricas do GQM (M1–M4 e regime `cold`) são quantitativas e analisadas com estatística não paramétrica (Mann-Whitney, Holm, $\Delta$ de Cliff com bootstrap, IC de Wilson e Fisher exato). |
| **Procedimentos** | **Experimento (de laboratório)** | O grupo controla o ambiente em contêineres Docker e manipula o fator (versão do Moodle), coletando dados via `httpx` e `axe-core` sem observação passiva em produção. |
| **Tempo** | **Transversal** | A coleta definitiva da S02 ocorreu em uma única janela experimental controlada ($N = 80$ `warm` e $N = 10$ `cold` por célula), sem acompanhamento longitudinal ao longo de versões ou meses. |
| **Controle** | **Experimento controlado** | Hardware host, runtime PHP 8.3, MariaDB 11.4, limites de 2 CPUs / 2 GB de RAM por instância, dados sintéticos, purga de quiz no `finally` e ordem contrabalanceada ABBA foram fixados, variando apenas a versão do Moodle. |
| **Nível de evidência** | **Moderado** | Alta validade interna (controle ambiental, ordem ABBA, sensibilidade sem 1ª requisição), porém validade externa e de construto limitadas por uso de 1 usuário sintético sem carga concorrente, dados sintéticos e medição restrita ao tempo de servidor (TTFB). |

---

## 4. Limitações do Estudo

Além das ameaças à validade detalhadas em [ameacas_validade.md](ameacas_validade.md), consolidam-se as principais limitações que delimitam o alcance das conclusões:

1. **Não isolamento da causa interna no código PHP do Moodle 5.3.1:** o experimento compara a versão como caixa-preta (efeito da mudança de versão) e identifica que `tentativa_quiz` regrediu +32,3%, mas não realizou *profiling* (ex.: Xdebug/XHProf, contagem de queries SQL no MariaDB ou *flamegraphs*) para apontar qual módulo ou consulta do Moodle 5.3.1 causou o acréscimo.
2. **Medição restrita ao servidor (TTFB via `httpx`):** não mede latência de rede real, download de ativos estáticos, renderização no navegador nem execução de JavaScript no cliente (o `axe-core` foi o único componente executado em Chromium).
3. **Ausência de carga concorrente e dados sintéticos:** a coleta utilizou 1 usuário sintético (`aluno_teste_1`), um curso pequeno e um questionário de 5 questões de múltipla escolha, sem simular dezenas ou milhares de alunos simultâneos nem bancos históricos de produção.
4. **Ambiente isolado sem plugins ou tema customizado:** os contêineres rodaram com o *core* padrão (`4.5.16` e `5.3.1`), 2 CPUs e 2 GB de RAM em um único notebook host; instalações reais têm plugins que podem alterar significativamente tanto o TTFB quanto a acessibilidade.
5. **Poder limitado em M3, M4 e `cold`:** com 0 erros em 360 requisições por versão, M3 só descarta taxas acima de ~1,06%; M4 depende de detecção automática do `axe-core` (há 1 regra incompleta por versão em `tentativa_quiz` que exige inspeção manual); e o regime `cold` ($n = 10$) é apenas descritivo.
