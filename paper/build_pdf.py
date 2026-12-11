#!/usr/bin/env python3
"""Build PAPER.pdf: a LaTeX-article look in Latin Modern Roman, matching the
typeface actually embedded in the reference report (verified from its font
dictionaries: LMRoman10/12 plus LM Math, no sans-serif).

Single column, US Letter, 1-inch margins, centred title block, indented
abstract, numbered sections, booktabs tables, captions below figures, folio at
the foot. No decorative rules.

Usage: python3 build_pdf.py   (run from paper/)
"""
import pathlib
import re
import subprocess
import tempfile

HERE = pathlib.Path(__file__).resolve().parent

CSS = r"""
@page {
  size: Letter;
  margin: 25mm 25mm 22mm 25mm;
  @bottom-center { content: counter(page); font-family: "LMRoman10"; font-size: 9pt; }
}
@page :first { @bottom-center { content: "1"; font-family: "LMRoman10"; font-size: 9pt; } }

html { font-family: "LMRoman10", "Latin Modern Math", serif; font-size: 10pt; line-height: 1.34; color: #000; }
body { margin: 0; }

.titleblock { text-align: center; margin: 0 0 14pt 0; }
.titleblock p { text-align: center; }
.titleblock h1 { font-size: 16pt; font-weight: bold; line-height: 1.22; margin: 0 0 12pt 0; }
.titleblock .authors { font-size: 11pt; margin: 0 0 2pt 0; }
.titleblock .affil { font-size: 9.5pt; margin: 0 0 10pt 0; }
.titleblock .date { font-size: 10pt; margin: 0 0 14pt 0; }

.abstract { margin: 0 20pt 16pt 20pt; }
.abstract h2 { font-size: 10.5pt; font-weight: bold; text-align: center; margin: 0 0 7pt 0; }
.abstract p { font-weight: normal; font-size: 9.2pt; line-height: 1.32; margin: 0 0 5pt 0; text-align: justify; }

h2 { font-size: 11.5pt; font-weight: bold; margin: 16pt 0 5pt 0; page-break-after: avoid; }
h3 { font-size: 10.2pt; font-weight: bold; margin: 11pt 0 3pt 0; page-break-after: avoid; }
p { margin: 0 0 3pt 0; text-align: justify; hyphens: auto; }
ul, ol { margin: 0 0 6pt 0; padding-left: 16pt; }
li { margin-bottom: 2pt; text-align: justify; }
hr { display: none; }

a { color: inherit; text-decoration: none; }
code { font-family: "LMMono10", "Courier", monospace; font-size: 8.8pt; }
pre { font-family: "LMMono10", "Courier", monospace; font-size: 8.2pt; line-height: 1.3;
      margin: 6pt 0 8pt 0; padding-left: 10pt; page-break-inside: avoid; }

figure { margin: 8pt 0 8pt 0; page-break-inside: avoid; text-align: center; }
figure img { margin-bottom: 4pt; max-width: 100%; }
img { max-width: 100%; height: auto; }
.caption, figcaption { font-size: 8.6pt; line-height: 1.3; text-align: justify; margin: 3pt 0 10pt 0; }
.caption em { font-style: normal; font-weight: bold; }

.tableblock { page-break-inside: auto; margin: 9pt 0 11pt 0; }
.tableblock.master { page-break-inside: avoid; }
td[rowspan] { vertical-align: top; font-weight: normal; }
.tcaption { font-size: 8.6pt; text-align: left; margin: 0 0 4pt 0; }
.tcaption strong { font-weight: bold; }
table { width: 100%; border-collapse: collapse; font-size: 8.4pt; line-height: 1.25;
        margin: 7pt 0 9pt 0; }
thead { display: table-header-group; }
th { text-align: left; font-weight: bold; padding: 3pt 4pt 3pt 0;
     border-top: 0.9pt solid #000; border-bottom: 0.5pt solid #000; }
td { padding: 2.4pt 4pt 2.4pt 0; vertical-align: top; }
tr { page-break-inside: avoid; }
tr:last-child td { border-bottom: 0.9pt solid #000; }

blockquote { margin: 5pt 16pt 7pt 16pt; font-size: 9.4pt; font-style: italic;
             line-height: 1.3; page-break-inside: avoid; }
blockquote p { margin: 0 0 3pt 0; }

.appendix { page-break-before: always; }
.appendix h2 { font-size: 12pt; }
sup { font-size: 7pt; }
"""

TITLE = "Can Language Models Execute Computational Biology? A Controlled Evaluation Across Protein Design, Variant-Effect Prediction and Molecular Docking"
SUBTITLE = "performance, provenance, and failure modes under three levels of tool access"
AUTHOR = "Toluwanimi Odunewu"
AFFIL = "AiSynth Labs"
DATE = "11 December 2026"


def md_to_html(md: str) -> str:
    with tempfile.NamedTemporaryFile('w', suffix='.md', delete=False) as fh:
        fh.write(md)
        path = fh.name
    out = subprocess.run(['pandoc', path, '-f', 'markdown+pipe_tables-implicit_figures',
                          '-t', 'html5'], capture_output=True, text=True, check=True)
    return out.stdout


def decorate(html: str) -> str:
    # figure captions first
    html = re.sub(r'<p>\s*<em>(Figure \d+\.)', r'<p class="caption"><em>\1', html)
    # bind each image to the caption that follows it
    html = re.sub(r'<p>\s*(<img[^>]+>)\s*</p>\s*<p class="caption">(.*?)</p>',
                  r'<figure>\1<figcaption class="caption">\2</figcaption></figure>',
                  html, flags=re.S)
    # bind each table caption to the table that follows it, so they never split
    def bind_table(m):
        caption = m.group(1)
        trailing = m.group(2)
        table = m.group(3)
        cls = 'tableblock master' if caption.startswith('Table 1.') else 'tableblock'
        if cls == 'tableblock master':
            table = group_model_rows(table)
        return (f'<div class="{cls}"><p class="tcaption"><strong>{caption}</strong>'
                f'{trailing}</p>{table}</div>')

    html = re.sub(r'<p>\s*<strong>(Table [0-9]+[a-z]?\.[^<]*)</strong>([^<]*)</p>\s*(<table[^>]*>.*?</table>)',
                  bind_table, html, flags=re.S)
    return html


def group_model_rows(table: str) -> str:
    """For the master table only: rowspan each model name over its three arm rows."""
    row_re = re.compile(r'<tr>.*?</tr>', re.S)
    rows = row_re.findall(table)
    if len(rows) != 15:
        return table
    cell_re = re.compile(r'(<tr>)\s*<td>(.*?)</td>', re.S)
    out, i = [], 0
    while i < len(rows):
        m = cell_re.match(rows[i])
        if not m or m.group(2) != cell_re.match(rows[i+1]).group(2) or \
           m.group(2) != cell_re.match(rows[i+2]).group(2):
            out.append(rows[i]); i += 1; continue
        model = m.group(2)
        out.append(rows[i].replace(f'<td>{model}</td>', f'<td rowspan="3">{model}</td>', 1))
        out.append(rows[i+1].replace(f'<td>{model}</td>', '', 1))
        out.append(rows[i+2].replace(f'<td>{model}</td>', '', 1))
        i += 3
    return row_re.sub(lambda _: out.pop(0), table)


def main() -> None:
    paper = (HERE / 'PAPER.md').read_text()
    appendix = (HERE / 'APPENDIX.md').read_text()

    lines = paper.splitlines()
    ai = next(i for i, l in enumerate(lines) if l.startswith('## Abstract'))
    abstract_end = next(i for i, l in enumerate(lines[ai:], ai)
                        if l.strip() == '---' and i > ai + 3)
    abstract_md = "\n".join(lines[ai:abstract_end]).replace('## Abstract', '', 1).strip()
    body_md = "\n".join(lines[abstract_end + 1:])

    html = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>{TITLE}</title>
<style>{CSS}</style></head><body>
<header class="titleblock">
  <h1>{TITLE}</h1>
  <p class="authors">{AUTHOR}</p>
  <p class="affil">{AFFIL}</p>
  <p class="date">{DATE}</p>
</header>
<section class="abstract"><h2>Abstract</h2>
{md_to_html(abstract_md)}
</section>
<p style="font-size:9.6pt; margin:0 0 4pt 0;"><span style="font-weight:bold">Keywords.</span>
language models, protein design, inverse folding, variant effect prediction, molecular
docking, retrieval, benchmark validity, agent behaviour.</p>
{decorate(md_to_html(body_md))}
<div class="appendix">{decorate(md_to_html(appendix))}</div>
</body></html>"""

    out_html = HERE / '_paper.html'
    out_html.write_text(html)
    from weasyprint import HTML
    HTML(string=html, base_url=str(HERE)).write_pdf(str(HERE / 'PAPER.pdf'))
    pdf = (HERE / 'PAPER.pdf').read_bytes()
    print(f'wrote PAPER.pdf: {len(pdf)/1e6:.2f} MB')


if __name__ == '__main__':
    main()
