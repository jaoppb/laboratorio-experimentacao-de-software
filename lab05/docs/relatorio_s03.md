# Consolidação da entrega da Sprint Lab05S03

**Issues:** #184 e #185 · **Estudo:** Moodle 4.5 LTS × Moodle 5.3 LTS, desempenho (TTFB e erros) e acessibilidade (`axe-core`)  
**Base empírica:** `dados/reais/` (#181) e [analise_s02.md](analise_s02.md) (#182)

Este documento é um índice da Sprint Lab05S03. O conteúdo detalhado de cada entrega permanece no documento ou artefato indicado.

## 1. Entregas e estado

| Entrega / item | Issue | Documento ou artefato | Estado |
|---|---|---|---|
| Estimativa de impacto institucional e global no mundo real | #184 | [impacto.md](impacto.md) | Entregue. |
| Conclusões, limitações e revisão final das 7 categorias da pesquisa | #184 | [conclusoes_limitacoes.md](conclusoes_limitacoes.md), [planejamento_pesquisa.md](planejamento_pesquisa.md) §6 | Entregue. |
| Rascunho do documento final (integrando plano, dados, análise, ameaças, impacto, conclusões e reaproveitamento) | #185 | [relatorio_final.md](../relatorio_final.md) | Entregue (rascunho versionado). |
| Rascunho da apresentação de 10 minutos (slides Marp + roteiro cronometrado e divisão de falas) | #185 | [apresentacao/slides.md](../apresentacao/slides.md), [apresentacao.md](apresentacao.md) | Entregue (rascunho versionado). |
| Atualização do índice de relatórios de sprint e guia central do Lab05 | #185 | [relatorio_s03.md](relatorio_s03.md), [relatorio_s02.md](relatorio_s02.md) §3, [README.md](../README.md) | Entregue. |

## 2. Síntese da S03

- **Impacto prático:** na navegação regular (Perfil A, 15 reqs/dia), o custo adicional do Moodle 5.3.1 é de +55,84 ms/aluno/dia (+0,47 h/dia para 30.000 alunos — imperceptível ao aluno). Em dias de avaliação (Perfil B, +10 reqs de `tentativa_quiz`), soma +1,38 h/dia extras concentradas na janela de prova.
- **Recomendação:** a migração para a linha 5.3 LTS (suporte de segurança até 01/10/2029) é recomendada, desde que precedida de *profiling* do fluxo de questionários (`tentativa_quiz`, +32,3% de TTFB) e validação prévia com plugins e carga reais.
- **Divisão da apresentação (10 min):** Gabriel Assis (0:00–3:00, slides 1–4) → João Pedro Peres (3:00–6:00, slides 5–6) → Marcela Campos (6:00–10:00, slides 7–11).
