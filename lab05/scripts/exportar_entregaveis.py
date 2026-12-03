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
<title>Lab05 — Relatório Final (Moodle 4.5 LTS × 5.3 LTS)</title>
{KATEX_HEAD}
<style>
  body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; line-height: 1.6; color: #1f2328; max-width: 920px; margin: 2rem auto; padding: 0 1.5rem; }}
  h1, h2, h3 {{ border-bottom: 1px solid #d0d7de; padding-bottom: 0.3rem; margin-top: 1.8rem; }}
  table {{ border-collapse: collapse; width: 100%; margin: 1rem 0; font-size: 0.92rem; }}
  th, td {{ border: 1px solid #d0d7de; padding: 0.45rem 0.65rem; text-align: left; }}
  th {{ background: #f6f8fa; }}
  blockquote {{ border-left: 4px solid #0969da; margin: 1rem 0; padding: 0.4rem 1rem; background: #f6f8fa; }}
  pre {{ background: #f6f8fa; padding: 0.9rem; border-radius: 6px; overflow-x: auto; }}
  code {{ background: #f6f8fa; padding: 0.15rem 0.35rem; border-radius: 4px; font-size: 0.9em; }}
  pre code {{ background: none; padding: 0; }}
  img {{ max-width: 100%; height: auto; display: block; margin: 1rem auto; border: 1px solid #e5e7eb; border-radius: 4px; }}
  @media print {{ body {{ max-width: none; margin: 0.5cm; }} h2 {{ page-break-after: avoid; }} img, table {{ page-break-inside: avoid; }} }}
</style>
</head>
<body>
{corpo}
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

