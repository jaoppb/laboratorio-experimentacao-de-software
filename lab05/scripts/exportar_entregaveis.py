"""Exporta o relatório final e os slides Marp para HTML autocontido (pronto para PDF).

Uso::

    python scripts/exportar_entregaveis.py

Gera:
- ``lab05/relatorio_final.html`` (com imagens PNG embutidas em base64 e KaTeX)
- ``lab05/apresentacao/slides.html`` (deck interativo com setas, imagens embutidas e print-to-PDF)
"""

from __future__ import annotations

import base64
import html
import re
import sys
from pathlib import Path

RAIZ_LAB05 = Path(__file__).resolve().parent.parent

KATEX_HEAD = """
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css">
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js"></script>
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/contrib/auto-render.min.js"
  onload="renderMathInElement(document.body, {delimiters: [{left: '$$', right: '$$', display: true}, {left: '$', right: '$', display: false}]});"></script>
"""


def _embutir_imagem(src: str, base_dir: Path) -> str:
    caminho = (base_dir / src).resolve()
    if caminho.is_file() and caminho.suffix.lower() == ".png":
        b64 = base64.b64encode(caminho.read_bytes()).decode("ascii")
        return f"data:image/png;base64,{b64}"
    return src


def _inline_md(texto: str, base_dir: Path) -> str:
    # Protege blocos de código inline
    codigos: list[str] = []

    def _salvar_codigo(m: re.Match[str]) -> str:
        codigos.append(f"<code>{html.escape(m.group(1))}</code>")
        return f"\x00CODE{len(codigos) - 1}\x00"

    texto = re.sub(r"`([^`]+)`", _salvar_codigo, texto)

    # Imagens ![alt](src)
    def _img(m: re.Match[str]) -> str:
        alt_raw, src = m.group(1), m.group(2)
        estilo = ""
        m_w = re.search(r"w:(\d+)", alt_raw)
        if m_w:
            estilo = f' style="max-width:{m_w.group(1)}px; width:100%;"'
            alt_clean = re.sub(r"w:\d+\s*", "", alt_raw).strip()
        else:
            alt_clean = alt_raw
        data_uri = _embutir_imagem(src, base_dir)
        return f'<img src="{data_uri}" alt="{html.escape(alt_clean)}"{estilo}>'

    texto = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", _img, texto)

    # Links [texto](url)
    def _link(m: re.Match[str]) -> str:
        return f'<a href="{html.escape(m.group(2))}">{m.group(1)}</a>'

    texto = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", _link, texto)
    texto = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", texto)
    texto = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", texto)

    for idx, bloco in enumerate(codigos):
        texto = texto.replace(f"\x00CODE{idx}\x00", bloco)
    return texto


def markdown_para_html(md: str, base_dir: Path) -> str:
    linhas = md.splitlines()
    out: list[str] = []
    i = 0
    n = len(linhas)

    while i < n:
        linha = linhas[i]
        strip = linha.strip()

        if not strip:
            i += 1
            continue

        if strip == "---":
            out.append("<hr>")
            i += 1
            continue

        # Bloco de código cercado
        if strip.startswith("```"):
            codigo_linhas: list[str] = []
            i += 1
            while i < n and not linhas[i].strip().startswith("```"):
                codigo_linhas.append(html.escape(linhas[i]))
                i += 1
            i += 1
            out.append(f"<pre><code>{chr(10).join(codigo_linhas)}</code></pre>")
            continue

        # Títulos
        m_h = re.match(r"^(#{1,6})\s+(.*)$", strip)
        if m_h:
            nivel = len(m_h.group(1))
            out.append(f"<h{nivel}>{_inline_md(m_h.group(2), base_dir)}</h{nivel}>")
            i += 1
            continue

        # Citação
        if strip.startswith(">"):
            cit: list[str] = []
            while i < n and linhas[i].strip().startswith(">"):
                cit.append(_inline_md(linhas[i].strip().lstrip(">").strip(), base_dir))
                i += 1
            out.append(f"<blockquote>{'<br>'.join(cit)}</blockquote>")
            continue

        # Tabela
        if strip.startswith("|") and i + 1 < n and re.match(r"^\|[\s:|-]+\|$", linhas[i + 1].strip()):
            cabecalho = [c.strip() for c in strip.strip("|").split("|")]
            i += 2
            corpo_rows: list[list[str]] = []
            while i < n and linhas[i].strip().startswith("|"):
                corpo_rows.append([c.strip() for c in linhas[i].strip().strip("|").split("|")])
                i += 1
            ths = "".join(f"<th>{_inline_md(c, base_dir)}</th>" for c in cabecalho)
            trs = "".join(
                "<tr>" + "".join(f"<td>{_inline_md(c, base_dir)}</td>" for c in row) + "</tr>"
                for row in corpo_rows
            )
            out.append(f"<table><thead><tr>{ths}</tr></thead><tbody>{trs}</tbody></table>")
            continue

        # Lista não ordenada
        if re.match(r"^[-*]\s+", strip):
            itens: list[str] = []
            while i < n and re.match(r"^\s*[-*]\s+", linhas[i]):
                item_txt = re.sub(r"^\s*[-*]\s+", "", linhas[i])
                itens.append(f"<li>{_inline_md(item_txt, base_dir)}</li>")
                i += 1
            out.append(f"<ul>{''.join(itens)}</ul>")
            continue

        # Lista ordenada
        if re.match(r"^\d+\.\s+", strip):
            itens_ord: list[str] = []
            while i < n and re.match(r"^\s*\d+\.\s+", linhas[i]):
                item_txt = re.sub(r"^\s*\d+\.\s+", "", linhas[i])
                itens_ord.append(f"<li>{_inline_md(item_txt, base_dir)}</li>")
                i += 1
            out.append(f"<ol>{''.join(itens_ord)}</ol>")
            continue

        # Parágrafo
        par: list[str] = []
        while (
            i < n
            and linhas[i].strip()
            and not linhas[i].strip().startswith(("#", ">", "|", "```", "---"))
            and not re.match(r"^\s*[-*]\s+", linhas[i])
            and not re.match(r"^\s*\d+\.\s+", linhas[i])
        ):
            par.append(_inline_md(linhas[i].strip(), base_dir))
            i += 1
        out.append(f"<p>{' '.join(par)}</p>")

    return "\n".join(out)


def exportar_relatorio() -> Path:
    origem = RAIZ_LAB05 / "relatorio_final.md"
    destino = RAIZ_LAB05 / "relatorio_final.html"
    corpo = markdown_para_html(origem.read_text(encoding="utf-8"), origem.parent)
    documento = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Lab 05 — Moodle 4.5 LTS × 5.3 LTS: Relatório Final</title>
<link rel="preconnect" href="https://fonts.googleapis.com" />
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet" />
{KATEX_HEAD}
<style>
  :root {{
    --bg: #f6f8fa; --card-bg: #ffffff; --border: #d0d7de; --text: #1f2328; --muted: #656d76;
    --primary: #0969da; --primary-hover: #085cc0; --primary-subtle: #ddf4ff;
    --code-bg: #f6f8fa; --shadow: 0 1px 3px rgba(31,35,40,0.08), 0 8px 24px rgba(66,74,83,0.08);
  }}
  @media (prefers-color-scheme: dark) {{
    :root {{
      --bg: #0d1117; --card-bg: #161b22; --border: #30363d; --text: #f0f6fc; --muted: #8b949e;
      --primary: #2f81f7; --primary-hover: #58a6ff; --primary-subtle: rgba(56,139,253,0.15);
      --code-bg: #21262d; --shadow: 0 1px 3px rgba(0,0,0,0.2), 0 8px 24px rgba(0,0,0,0.4);
    }}
  }}
  * {{ box-sizing: border-box; }}
  body {{ font-family: 'Inter', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; line-height: 1.65; background: var(--bg); color: var(--text); margin: 0; padding: 0; }}
  .topbar {{ background: var(--card-bg); border-bottom: 1px solid var(--border); padding: 0.9rem 1.5rem; position: sticky; top: 0; z-index: 20; }}
  .topbar-inner {{ max-width: 1020px; margin: 0 auto; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 0.75rem; }}
  .topbar-title {{ display: flex; align-items: center; gap: 0.6rem; font-weight: 700; font-size: 0.95rem; }}
  .badge {{ padding: 0.2rem 0.6rem; background: var(--primary-subtle); color: var(--primary); border-radius: 9999px; font-size: 0.75rem; font-weight: 700; }}
  .topbar-actions {{ display: flex; gap: 0.5rem; flex-wrap: wrap; }}
  .btn {{ display: inline-flex; align-items: center; gap: 0.35rem; padding: 0.4rem 0.85rem; border-radius: 6px; font-size: 0.82rem; font-weight: 600; text-decoration: none; border: 1px solid var(--border); color: var(--text); background: var(--card-bg); }}
  .btn:hover {{ border-color: var(--primary); color: var(--primary); }}
  .btn-primary {{ background: var(--primary); border-color: transparent; color: #fff; }}
  .btn-primary:hover {{ background: var(--primary-hover); color: #fff; }}
  .container {{ max-width: 1020px; margin: 2rem auto; padding: 0 1.5rem 3rem; }}
  .kpi-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 1rem; margin-bottom: 1.75rem; }}
  .kpi {{ background: var(--card-bg); border: 1px solid var(--border); border-radius: 10px; padding: 1.1rem 1.25rem; box-shadow: var(--shadow); }}
  .kpi-label {{ font-size: 0.75rem; text-transform: uppercase; letter-spacing: 0.04em; color: var(--muted); font-weight: 600; }}
  .kpi-value {{ font-size: 1.55rem; font-weight: 800; color: var(--primary); margin: 0.25rem 0; }}
  .kpi-sub {{ font-size: 0.8rem; color: var(--muted); }}
  .article {{ background: var(--card-bg); border: 1px solid var(--border); border-radius: 12px; padding: 2.25rem 2.5rem; box-shadow: var(--shadow); }}
  h1 {{ font-size: 1.85rem; font-weight: 800; letter-spacing: -0.02em; margin-top: 0; border-bottom: 1px solid var(--border); padding-bottom: 0.5rem; }}
  h2 {{ font-size: 1.35rem; font-weight: 700; margin-top: 2.2rem; border-bottom: 1px solid var(--border); padding-bottom: 0.35rem; color: var(--text); }}
  h3 {{ font-size: 1.08rem; font-weight: 700; margin-top: 1.5rem; color: var(--primary); }}
  a {{ color: var(--primary); }}
  table {{ border-collapse: collapse; width: 100%; margin: 1.1rem 0; font-size: 0.88rem; display: block; overflow-x: auto; }}
  th, td {{ border: 1px solid var(--border); padding: 0.5rem 0.7rem; text-align: left; }}
  th {{ background: var(--code-bg); font-weight: 600; }}
  blockquote {{ border-left: 4px solid var(--primary); margin: 1rem 0; padding: 0.6rem 1rem; background: var(--code-bg); border-radius: 0 6px 6px 0; }}
  pre {{ background: var(--code-bg); padding: 1rem; border-radius: 8px; overflow-x: auto; border: 1px solid var(--border); }}
  code {{ background: var(--code-bg); padding: 0.15rem 0.35rem; border-radius: 4px; font-size: 0.88em; }}
  pre code {{ background: none; padding: 0; }}
  img {{ max-width: 100%; height: auto; display: block; margin: 1.25rem auto; border: 1px solid var(--border); border-radius: 8px; background: #fff; padding: 0.35rem; }}
  hr {{ border: 0; border-top: 1px solid var(--border); margin: 1.75rem 0; }}
  footer {{ text-align: center; color: var(--muted); font-size: 0.82rem; padding: 1.5rem 0 2.5rem; }}
  @media (max-width: 640px) {{ .article {{ padding: 1.25rem; }} }}
  @media print {{ .topbar {{ display: none; }} body {{ background: #fff; color: #000; }} .article {{ border: none; box-shadow: none; padding: 0; }} h2 {{ page-break-after: avoid; }} img, table {{ page-break-inside: avoid; }} }}
</style>
</head>
<body>
<nav class="topbar">
  <div class="topbar-inner">
    <div class="topbar-title">
      <span class="badge">Lab 05</span>
      <span>Moodle 4.5 LTS × 5.3 LTS</span>
    </div>
    <div class="topbar-actions">
      <a class="btn" href="../">← Portal dos Labs</a>
      <a class="btn" href="./slides.html">Slides (10 min)</a>
      <a class="btn btn-primary" href="https://github.com/jaoppb/laboratorio-experimentacao-de-software/tree/main/lab05" target="_blank" rel="noopener">Repositório GitHub</a>
    </div>
  </div>
</nav>
<main class="container">
  <div class="kpi-grid">
    <div class="kpi">
      <div class="kpi-label">Amostra Real (Docker)</div>
      <div class="kpi-value">720 reqs</div>
      <div class="kpi-sub">640 warm (N=80) + 80 cold (N=10)</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Maior Regressão (Quiz)</div>
      <div class="kpi-value">+32,3%</div>
      <div class="kpi-sub">+16,50 ms · Δ Cliff = 1,00 (U = 0)</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Erros HTTP (M3)</div>
      <div class="kpi-value">0 / 720</div>
      <div class="kpi-sub">IC 95% Wilson [0,00%; 1,06%]</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Acessibilidade (M4)</div>
      <div class="kpi-value">Sem diferença</div>
      <div class="kpi-sub">2 violações serious iguais no quiz</div>
    </div>
  </div>
  <article class="article">
{corpo}
  </article>
</main>
<footer>Laboratório de Experimentação de Software • PUC Minas • Lab 05</footer>
</body>
</html>
"""
    destino.write_text(documento, encoding="utf-8")
    return destino


def exportar_slides() -> Path:
    origem = RAIZ_LAB05 / "apresentacao" / "slides.md"
    destino = RAIZ_LAB05 / "apresentacao" / "slides.html"
    bruto = origem.read_text(encoding="utf-8")
    # Remove frontmatter YAML (--- ... ---)
    if bruto.startswith("---"):
        partes = bruto.split("---", 2)
        bruto = partes[2] if len(partes) >= 3 else bruto
    slides_md = [s.strip() for s in re.split(r"\n---\n", bruto) if s.strip()]

    secoes: list[str] = []
    total = len(slides_md)
    for idx, s_md in enumerate(slides_md, start=1):
        conteudo = markdown_para_html(s_md, origem.parent)
        secoes.append(
            f'<section class="slide" data-index="{idx}">'
            f'<div class="slide-body">{conteudo}</div>'
            f'<div class="slide-footer">Lab05 · Moodle 4.5 LTS × 5.3 LTS · {idx}/{total}</div>'
            f"</section>"
        )

    documento = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Lab05 — Apresentação (Moodle 4.5 LTS × 5.3 LTS)</title>
{KATEX_HEAD}
<style>
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: #111827; color: #1f2328; }}
  .slide {{ display: none; width: 100vw; height: 100vh; padding: 3rem 4.5rem; background: #ffffff; flex-direction: column; justify-content: space-between; overflow: auto; }}
  .slide.active {{ display: flex; }}
  .slide-body h1 {{ font-size: 2.3rem; color: #0f172a; margin-bottom: 0.4rem; }}
  .slide-body h2 {{ font-size: 1.7rem; color: #0969da; border-bottom: 2px solid #e5e7eb; padding-bottom: 0.35rem; margin-top: 0; }}
  .slide-body li, .slide-body p {{ font-size: 1.15rem; line-height: 1.5; }}
  .slide-body table {{ border-collapse: collapse; width: 100%; font-size: 1rem; margin: 0.8rem 0; }}
  .slide-body th, .slide-body td {{ border: 1px solid #d0d7de; padding: 0.4rem 0.6rem; text-align: left; }}
  .slide-body th {{ background: #f6f8fa; }}
  .slide-body blockquote {{ border-left: 4px solid #0969da; background: #f6f8fa; padding: 0.6rem 1rem; margin: 0.8rem 0; font-size: 1.1rem; }}
  .slide-body img {{ max-height: 46vh; width: auto; display: inline-block; margin: 0.4rem; border: 1px solid #e5e7eb; }}
  .slide-footer {{ font-size: 0.85rem; color: #6b7280; text-align: right; border-top: 1px solid #e5e7eb; padding-top: 0.4rem; }}
  .controls {{ position: fixed; bottom: 1rem; left: 1.5rem; z-index: 10; display: flex; gap: 0.5rem; }}
  .controls button {{ padding: 0.35rem 0.75rem; border: 1px solid #cbd5e1; background: #f8fafc; border-radius: 4px; cursor: pointer; font-size: 0.9rem; }}
  @media print {{
    body {{ background: #fff; }}
    .controls {{ display: none; }}
    .slide {{ display: flex !important; page-break-after: always; height: 100vh; }}
  }}
</style>
</head>
<body>
<div class="controls">
  <button onclick="mover(-1)">← Anterior</button>
  <button onclick="mover(1)">Próximo →</button>
</div>
{''.join(secoes)}
<script>
  const slides = Array.from(document.querySelectorAll('.slide'));
  let atual = 0;
  function mostrar(i) {{
    atual = Math.max(0, Math.min(slides.length - 1, i));
    slides.forEach((s, idx) => s.classList.toggle('active', idx === atual));
  }}
  function mover(delta) {{ mostrar(atual + delta); }}
  document.addEventListener('keydown', (e) => {{
    if (['ArrowRight', ' ', 'PageDown'].includes(e.key)) mover(1);
    if (['ArrowLeft', 'PageUp'].includes(e.key)) mover(-1);
  }});
  mostrar(0);
</script>
</body>
</html>
"""
    destino.write_text(documento, encoding="utf-8")
    return destino


def main() -> int:
    rel = exportar_relatorio()
    sld = exportar_slides()
    print(f"Exportado: {rel}")
    print(f"Exportado: {sld}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

