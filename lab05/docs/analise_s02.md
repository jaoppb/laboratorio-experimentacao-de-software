# Análise Estatística da Sprint S02 (M1–M4) com Dados Reais

**Issues:** #175 (pipeline) e #182 (refeita com os dados reais do #181) · **Papel:** C (Análise e Impacto) · **Responsável:** Marcela Campos  
**Dados:** `dados/reais/` (Moodle 4.5.16 × 5.3.1 em Docker, coletados no #181, `meta.origem = real`, validados por `validar_s02.py`)  
**Código:** `scripts/analisar_s02.py` · **Saída:** `dados/reais/analise_s02.json`  
**Referências:** `plano_analise.md` (#165), `plano_coleta_instrumentacao.md` (§8), `analise_piloto.md` (#167) e `ameacas_validade.md` (#183)

> A versão anterior deste documento usava dados simulados (hoje em `dados/reais_simulado/`) e foi substituída. Todos os números abaixo vêm de `dados/reais/analise_s02.json`.

---

## 1. Escopo

- **M1 (TTFB) e M2 (tempo total):** série `warm`, N = 80 por tela e versão (640 requisições). Mediana, IQR, média, desvio-padrão, p50 e p95; Mann-Whitney bicaudal com ajuste de Holm entre as 4 telas; Δ de Cliff com IC 95% bootstrap (10.000 reamostras) e razão entre medianas.
- **Cold:** N = 10 por tela e versão (80 requisições), com purga de cache antes de cada requisição. Só descritivo (n pequeno), com a penalidade cold/warm.
- **M3 (erros HTTP):** proporção de 5xx/timeout com IC 95% de Wilson e Fisher exato.
- **M4 (axe-core):** distribuição por severidade e Wilcoxon pareado por regra WCAG, quando aplicável.
- **Sensibilidade:** M1 refeito sem a repetição 1 (§3.3).

## 2. Decisões de método

| Tema | Decisão | Motivo |
|---|---|---|
| Cache | `warm` e `cold` coletados e analisados separadamente. | Fecha o P11: misturar a 1ª requisição fria distorce média e p95. |
| Teste de M1/M2 | Mann-Whitney bicaudal, α = 0,05, com Holm nas 4 telas. | Distribuições assimétricas e com caudas; 4 comparações sobre a mesma coleta. |
| Efeito | Δ de Cliff (5.3 contra 4.5), IC 95% bootstrap, limiares de Romano et al. | Plano #165 §4. |
| Reprodutibilidade | Semente 175, fluxos independentes por tela e métrica. | Mesmos dados e versões de numpy/scipy dão o mesmo JSON (`tests/test_analisar_s02.py`). |
| Unidade pareada de M4 | Regra WCAG (nós afetados por regra, somados entre telas). Alternativa: regra × tela. | Com 4 telas o Wilcoxon exato não passa de p = 0,125. Por regra, o teste só tem poder se ao menos 6 regras diferirem entre as versões (p mínimo 2/2⁶ = 0,03125). Ver §6. |

## 3. M1 e M2: desempenho `warm` (N = 80 por célula)

### 3.1. M1: TTFB

| Tela | 4.5: mediana (IQR) | 5.3: mediana (IQR) | Razão 5.3/4.5 | Δ de Cliff [IC 95%] | p Holm |
|---|---|---|---|---|---|
| login | 13,71 (1,89) | 15,49 (1,73) | 1,130 (+13,0%) | 0,56 grande [0,40; 0,71] | 1,7·10⁻⁹ |
| dashboard | 64,08 (4,67) | 66,07 (6,85) | 1,031 (+3,1%) | 0,35 médio [0,18; 0,51] | 1,3·10⁻⁴ |
| curso | 51,48 (2,81) | 56,09 (3,43) | 1,090 (+9,0%) | 0,81 grande [0,69; 0,91] | 4,1·10⁻¹⁸ |
| tentativa_quiz | 51,12 (1,79) | 67,62 (4,19) | 1,323 (+32,3%) | 1,00 grande [1,00; 1,00] | 3,8·10⁻²⁷ |

Valores em ms. Médias e p95 (4.5 → 5.3): login 20,24 → 22,18 e 18,80 → 20,31; dashboard 66,88 → 69,39 e 73,82 → 78,14; curso 53,12 → 58,47 e 59,82 → 65,75; tentativa_quiz 51,67 → 69,24 e 55,72 → 75,56.

Leitura:
- Nas 4 telas o TTFB mediano é maior no 5.3, e as 4 diferenças são significativas após Holm (p ajustado < 0,001).
- O efeito é **pequeno em termos absolutos** (+2 a +5 ms) em `login`, `dashboard` e `curso`, mas consistente (Δ de Cliff de 0,35 a 0,81, ICs longe de zero).
- Em `tentativa_quiz` a diferença é a maior: +32,3% na mediana (+16,5 ms) e Δ = 1,00, ou seja, **todas** as 80 medições do 5.3 ficaram acima das 80 do 4.5 (U = 0). É a tela com o efeito mais forte e deve ser a primeira a investigar.
- A dispersão `warm` é baixa (IQR de 1,7 a 6,9 ms), o que explica Δ de Cliff alto mesmo com diferenças de poucos milissegundos. Significância estatística aqui não implica relevância prática: o impacto é discutido no #184.

### 3.2. M2: tempo total

| Tela | 4.5: mediana | 5.3: mediana | Razão | Δ de Cliff | p Holm |
|---|---|---|---|---|---|
| login | 13,92 | 15,71 | 1,129 | 0,55 grande | 3,0·10⁻⁹ |
| dashboard | 64,56 | 66,55 | 1,031 | 0,35 médio | 1,6·10⁻⁴ |
| curso | 51,94 | 56,55 | 1,089 | 0,81 grande | 4,6·10⁻¹⁸ |
| tentativa_quiz | 51,55 | 68,07 | 1,320 | 1,00 grande | 3,7·10⁻²⁷ |

O tempo total acompanha o TTFB quase exatamente (o corpo da resposta é pequeno e local), então M2 não acrescenta informação independente de M1 neste ambiente.

### 3.3. Sensibilidade: sem a repetição 1

Na série `warm`, a repetição 1 de `login`, `dashboard` e `curso` ficou muito acima da mediana (por exemplo, `login` 457,48 ms no 4.5 e 499,59 ms no 5.3, contra medianas de ~14 e ~15 ms): é efeito de 1ª requisição, não de cache purgado de propósito. Refazendo M1 só com as repetições 2 a 80 (n = 79):

| Tela | Mediana 4.5 | Mediana 5.3 | Razão | Δ de Cliff [IC 95%] | p Holm |
|---|---|---|---|---|---|
| login | 13,70 | 15,49 | 1,131 | 0,58 [0,42; 0,72] | 8,3·10⁻¹⁰ |
| dashboard | 64,07 | 66,05 | 1,031 | 0,36 [0,19; 0,52] | 9,6·10⁻⁵ |
| curso | 51,45 | 56,07 | 1,090 | 0,83 [0,71; 0,92] | 9,3·10⁻¹⁹ |
| tentativa_quiz | 51,11 | 67,61 | 1,323 | 1,00 [1,00; 1,00] | 8,0·10⁻²⁷ |

As conclusões não mudam: medianas, razões e significância são praticamente idênticas. O ponto atípico afeta média, desvio e máximo (por isso `login` tem média 20,24 contra mediana 13,71), mas não a análise principal, que usa medianas e testes por postos.

## 4. Cache frio (`cold`, N = 10 por célula, descritivo)

| Tela | 4.5 cold: mediana | 5.3 cold: mediana | Penalidade 4.5 (cold/warm) | Penalidade 5.3 | Razão cold 5.3/4.5 |
|---|---|---|---|---|---|
| login | 427,72 | 464,25 | 31,2× | 30,0× | 1,085 |
| dashboard | 553,12 | 597,30 | 8,6× | 9,0× | 1,080 |
| curso | 533,05 | 590,22 | 10,4× | 10,5× | 1,107 |
| tentativa_quiz | 133,77 | 156,99 | 2,6× | 2,3× | 1,174 |

Medianas em ms.

- Com purga de cache a cada requisição, o TTFB sobe de **2,3× a 31×** em relação ao regime `warm`. O `login` (público) é o mais sensível.
- Em todas as telas o 5.3 fica entre **8% e 17%** acima do 4.5 também no frio, no mesmo sentido do `warm`. Com n = 10 por célula não há teste inferencial, então isso é indício e não conclusão.

## 5. M3: erros HTTP

| Versão | Erros (5xx/timeout) | n | Proporção | IC 95% de Wilson |
|---|---|---|---|---|
| 4.5 | 0 | 360 (320 warm + 40 cold) | 0,00% | [0,00%; 1,06%] |
| 5.3 | 0 | 360 | 0,00% | [0,00%; 1,06%] |

Fisher exato: p = 1,0. Nenhuma falha foi observada em 720 requisições, e o limite superior do IC (1,06%) mostra que o experimento só exclui taxas de erro acima de ~1% por versão. Como o runner agora registra 5xx e timeouts (#174), o 0 é um resultado medido e não uma consequência do runner abortar.

## 6. M4: acessibilidade (axe-core, WCAG 2.0/2.1 A e AA)

| Tela | Violações 4.5 | Violações 5.3 |
|---|---|---|
| login | 0 | 0 |
| dashboard | 0 | 0 |
| curso | 0 | 0 |
| tentativa_quiz | 2 | 2 |

| Regra (tela) | Severidade | Nós afetados 4.5 | Nós afetados 5.3 |
|---|---|---|---|
| `aria-hidden-focus` (tentativa_quiz) | serious | 5 | 5 |
| `label-content-name-mismatch` (tentativa_quiz) | serious | 6 | 6 |

Distribuição por severidade: 2 `serious` e 0 nas demais, nas duas versões.

**Resultado: nenhuma diferença de acessibilidade entre 4.5 e 5.3.** As mesmas 2 regras são violadas, com o mesmo número de nós afetados, só na tentativa do quiz. O Wilcoxon pareado por regra **não é aplicável**: todas as diferenças pareadas são 0 (idem por regra × tela).

Sobre o limite de poder apontado no piloto: trocar a unidade pareada de "tela" (4 pares, p mínimo 0,125) para "regra WCAG" só resolve o problema se houver variação entre versões. Aqui existem apenas 2 regras com violação e nenhuma delas difere, então o ganho de poder não se materializa nem faria diferença: o dado é de **igualdade**, e o resultado é reportado de forma descritiva. Limite: o axe-core só reporta as regras violadas por nome (as aprovadas vêm só como contagem), por isso a unidade pareada considera apenas regras com violação.

As contagens de regras aprovadas diferem pouco (`tentativa_quiz`: 32 no 4.5 e 33 no 5.3), sem relevância para a conclusão. Há 1 regra "incompleta" por versão nessa tela, que exigiria revisão manual (fora do escopo do axe automático).

## 7. Síntese

| Métrica | Resultado |
|---|---|
| M1 TTFB `warm` | 5.3 mais lento nas 4 telas (+3% a +32% na mediana), todas significativas após Holm; efeito prático pequeno em 3 telas e grande em `tentativa_quiz`. |
| M2 tempo total | Mesmo padrão de M1. |
| Cold | 5.3 entre 8% e 17% mais lento (descritivo, n = 10). |
| M3 erros | 0 em 360 requisições por versão, sem diferença. |
| M4 acessibilidade | Sem diferença: mesmas 2 violações `serious` em `tentativa_quiz`. |

## 8. Reprodutibilidade

```bash
cd lab05
python scripts/validar_s02.py --dir dados/reais --repeticoes 80 --repeticoes-cold 10
python scripts/analisar_s02.py            # grava dados/reais/analise_s02.json
python -m pytest tests/test_analisar_s02.py -v
```

O teste `test_analise_real_versionada_coincide_com_recalculo` confere que o JSON versionado coincide com o recálculo sobre o CSV real.
