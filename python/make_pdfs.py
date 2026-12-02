"""Build the A4 PDFs in docs/pdf/ from the markdown docs.

    python python/make_pdfs.py

Writes docs/pdf/memo.html + memo.pdf (one page) and docs/pdf/ba_pack.html + ba_pack.pdf.
Needs a Chrome or Chromium binary: set CHROME=/path/to/chrome, otherwise common names are tried.
"""
import html
import os
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
OUT = DOCS / "pdf"
OUT.mkdir(exist_ok=True)

FOOT = "Owen Tsai · RBA surcharge reform: a self-directed BA practice project · Public RBA data only. Not KPay data. Not affiliated with KPay or the RBA."


def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"\*(.+?)\*", r"<i>\1</i>", t)
    t = re.sub(r"`(.+?)`", r"<code>\1</code>", t)
    t = re.sub(r"\[(.+?)\]\((.+?)\)", r"\1", t)
    return t


def section(md, heading):
    """Lines under a '## heading' (prefix match) up to the next '## '."""
    lines = md.splitlines()
    out, on = [], False
    for ln in lines:
        if ln.startswith("## "):
            if on:
                break
            on = ln[3:].strip().startswith(heading)
            continue
        if on:
            out.append(ln)
    return out


def table(lines, keep=None, widths=None, cls=""):
    rows = [ln for ln in lines if ln.startswith("|")]
    rows = [r for r in rows if not re.match(r"^\|[\s|:-]+\|$", r)]
    cells = [[c.strip() for c in r.strip().strip("|").split("|")] for r in rows]
    head, body = cells[0], cells[1:]
    idx = [head.index(k) for k in keep] if keep else list(range(len(head)))
    cg = "".join(f'<col style="width:{w}">' for w in widths) if widths else ""
    h = "".join(f"<th>{inline(head[i])}</th>" for i in idx)
    b = "".join("<tr>" + "".join(f"<td>{inline(r[i] if i < len(r) else '')}</td>" for i in idx) + "</tr>" for r in body)
    return f'<table class="{cls}"><colgroup>{cg}</colgroup><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table>'


def paras(lines):
    out, buf, lst = [], [], []
    def flush():
        if buf:
            out.append("<p>" + inline(" ".join(buf)) + "</p>"); buf.clear()
        if lst:
            out.append("<ul>" + "".join(f"<li>{inline(x)}</li>" for x in lst) + "</ul>"); lst.clear()
    for ln in lines:
        s = ln.strip()
        if not s or s.startswith("|"):
            flush(); continue
        if s.startswith("- "):
            if buf: flush()
            lst.append(s[2:]); continue
        m = re.match(r"^\d+\.\s+(.*)", s)
        if m:
            if buf: flush()
            lst.append(m.group(1)); continue
        if s.startswith(">"):
            flush(); out.append('<p class="note">' + inline(s.lstrip("> ")) + "</p>"); continue
        if lst: flush()
        buf.append(s)
    flush()
    return "\n".join(out)


CSS = """
@page { size: A4; margin: 12mm 14mm 13mm 14mm;
  @bottom-left { content: "%s"; font: 6.8pt Inter, sans-serif; color: #6b6b6b; }
  @bottom-right { content: counter(page) " / " counter(pages); font: 6.8pt Inter, sans-serif; color: #6b6b6b; } }
* { box-sizing: border-box; }
html { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body { margin: 0; font: 8.5pt/1.4 Inter, "DejaVu Sans", sans-serif; color: #1d1d1f; }
h1, h2, h3 { font-family: "Inter Display", Inter, sans-serif; color: #14213d; margin: 0; line-height: 1.15; }
h1 { font-size: 19pt; font-weight: 800; letter-spacing: -0.01em; }
h2 { font-size: 11.5pt; font-weight: 700; margin: 10pt 0 4pt; padding-top: 4.5pt; border-top: 1.2pt solid #14213d; }
h3 { font-size: 9.5pt; font-weight: 700; margin: 7pt 0 2pt; }
p { margin: 0 0 4pt; } ul { margin: 0 0 4pt; padding-left: 12pt; } li { margin: 0 0 2pt; }
.kicker { font: 600 7.5pt Inter, sans-serif; letter-spacing: .08em; text-transform: uppercase; color: #c2571f; margin-bottom: 4pt; }
.sub { font-size: 10pt; color: #3a3a3c; margin: 4pt 0 6pt; }
.note { font-size: 7.8pt; color: #55555a; border-left: 2pt solid #c2571f; padding: 2pt 0 2pt 6pt; margin: 6pt 0; }
code { font: 7.8pt "DejaVu Sans Mono", monospace; background: #f1efe9; padding: 0 2pt; border-radius: 2pt; }
table { width: 100%%; border-collapse: collapse; table-layout: fixed; margin: 2pt 0 6pt; font-size: 7.1pt; line-height: 1.3; }
th { text-align: left; font-weight: 700; color: #14213d; border-bottom: 1pt solid #14213d; padding: 2pt 3.5pt; vertical-align: bottom; }
td { border-bottom: .5pt solid #d6d3cc; padding: 2.2pt 3.5pt; vertical-align: top; overflow-wrap: anywhere; }
tr { break-inside: avoid; }
td code { font-size: 6.6pt; }
.kpis { display: grid; grid-template-columns: repeat(4, 1fr); gap: 6pt; margin: 6pt 0 4pt; }
.kpi { border: .8pt solid #d6d3cc; border-top: 2.4pt solid #c2571f; padding: 5pt 6pt; border-radius: 2pt; }
.kpi b { display: block; font: 800 15pt "Inter Display", Inter, sans-serif; color: #14213d; }
.kpi span { font-size: 7.4pt; color: #3a3a3c; line-height: 1.3; display: block; }
.page { break-before: page; }
.figs { display: grid; grid-template-columns: 1fr; gap: 5pt; justify-items: center; }
.figs img { width: 100%%; border: .5pt solid #e4e1da; }
.figs img.narrow { width: 70%%; }
.meta { font-size: 8pt; color: #3a3a3c; margin: 6pt 0 2pt; display: grid; gap: 1pt; }
.memo h2 { font-size: 10pt; margin: 7pt 0 2.5pt; padding-top: 3.5pt; }
.memo p, .memo li { font-size: 8.6pt; line-height: 1.4; }
.memo li { margin-bottom: 1.6pt; }
.memo h1 { font-size: 15pt; }
.memo .meta { font-size: 7.8pt; }
""" % FOOT


def doc(title, body, extra_class=""):
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{html.escape(title)}</title>'
            f'<style>{CSS}</style></head><body class="{extra_class}">{body}</body></html>')


def chrome():
    for c in [os.environ.get("CHROME"), "/opt/pw-browsers/chromium", "chromium", "chromium-browser", "google-chrome",
              "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"]:
        if c and (Path(c).exists() or shutil.which(c)):
            return c
    raise SystemExit("No Chrome found: set CHROME=/path/to/chrome")


def to_pdf(html_path, pdf_path):
    subprocess.run([chrome(), "--headless=new", "--no-sandbox", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={pdf_path}", html_path.as_uri()], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


read = lambda n: (DOCS / n).read_text(encoding="utf-8")

# ---------- memo ----------
memo = read("memo.md").splitlines()
title = memo[0].lstrip("# ").strip()
meta = [ln for ln in memo[1:8] if ln.startswith("**")]
rest = memo[1 + len(meta) + 1:]
body = [f'<div class="kicker">Recommendation memo</div><h1>{inline(title.replace("Memo: ", "")[:1].upper() + title.replace("Memo: ", "")[1:])}</h1>',
        '<div class="meta">' + "".join(f"<div>{inline(m)}</div>" for m in meta) + "</div>"]
cur = []
for ln in rest:
    if ln.startswith("## "):
        if cur:
            body.append(paras(cur)); cur = []
        body.append(f"<h2>{inline(ln[3:])}</h2>")
    else:
        cur.append(ln)
body.append(paras(cur))
(OUT / "memo.html").write_text(doc(title, "\n".join(body), "memo"), encoding="utf-8")

# ---------- business analysis pack ----------
case = read("case_study.md")
req = read("requirements.md")
flows = read("process_flows.md")
stories = read("user_stories.md")
case_lines = case.splitlines()
sub = re.search(r"\*\*Subtitle\.\*\* (.+)", case).group(1)
intro = re.search(r"\*\*Intro\.\*\* (.+)", case).group(1)
notice = re.search(r"^> (.+)$", case, re.M).group(1)
answer = paras(section(case, "The answer"))
skills = table(section(case, "Business analysis skills shown"), keep=["Skill", "What the project shows", "Artefact"],
               widths=["20%", "55%", "25%"])

kpis = """<div class="kpis">
<div class="kpi"><b>A$4,279</b><span>more a year for the illustrative merchant that used to surcharge 1%</span></div>
<div class="kpi"><b>0.87%</b><span>price rise that keeps profit unchanged (about 17 cents on A$20)</span></div>
<div class="kpi"><b>A$442</b><span>full interchange saving a year from the new caps (0.098pp of card sales)</span></div>
<div class="kpi"><b>A$1,688</b><span>a year from a plan review to the median fee: 3.8 times the reform saving</span></div>
</div>"""

p1 = f"""<div class="kicker">Self-directed business analyst practice project</div>
<h1>RBA card surcharge reform</h1>
<p class="sub">{inline(sub)}</p>
<p>{inline(intro)}</p>
<p class="note">{inline(notice)}</p>
<h2>The answer</h2>{answer}{kpis}
<h2>Business analysis skills shown</h2>{skills}"""

p2 = f"""<div class="page"></div>
<h2>1. Problem statement</h2>{paras(section(req, "A. Problem statement"))}
<h2>2. Business questions</h2>{table(section(req, "C. Business questions"), widths=["8%", "70%", "22%"])}
<h2>3. Stakeholders</h2>{table(section(req, "B. Stakeholders"), keep=["Stakeholder", "What they care about", "Impact of the reform", "Influence", "Interest", "Decision this analysis supports"], widths=["18%", "18%", "24%", "9%", "8%", "23%"])}
<h2>4. Scope</h2>{table(section(req, "E. Scope"), widths=["50%", "50%"])}
<h3>Assumptions and constraints</h3>{paras(section(req, "F. Assumptions"))}"""

p3 = f"""<div class="page"></div>
<h2>5. Requirements register</h2>{table(section(req, "D. Requirements register"), keep=["REQ ID", "Requirement", "Type", "Priority", "Acceptance criteria", "Status / evidence"], widths=["8%", "28%", "11%", "8%", "29%", "16%"])}
<h2>6. User stories: merchant card-cost calculator</h2>{table(section(stories, "") or stories.splitlines(), keep=["ID", "Persona", "User story", "Acceptance criteria (Given / When / Then)", "Priority"], widths=["7%", "12%", "34%", "39%", "8%"])}"""

p4 = f"""<div class="page"></div>
<h2>7. Process: as-is and to-be merchant payment flow</h2>
<p>* marks a step that changes after the reform. Diagrams in Mermaid: docs/process_flows.md.</p>
{table(section(flows, "Step table"), widths=["6%", "15%", "24%", "33%", "22%"])}
<h2>8. Model, scenarios and sensitivity</h2>
<p>One cost formula, held in a SQL table macro and rebuilt in the Excel model, runs 27 core scenarios (3 turnover x 3 card share x 3 pass-through) and 81 dashboard rows (x 3 surcharge levels). Each of 11 inputs is then moved to its low and high case on its own.</p>
<div class="figs"><img src="../images/scenario_heatmap.png" alt="Scenario heatmap"><img class="narrow" src="../images/tornado.png" alt="Sensitivity tornado"></div>"""

p5 = f"""<div class="page"></div>
<h2>9. Verification</h2>
<ul>
<li><b>Two implementations agree.</b> The Excel model, recalculated in LibreOffice, matches the SQL engine to the cent on all 27 scenarios, the base case and all 11 sensitivity rows (python/verify_workbook.py).</li>
<li><b>National cross-check.</b> Applying the new caps to every Visa, Mastercard and eftpos transaction in RBA table C12 gives about A$1.07bn a year, 18% above the RBA's ~A$910m. The bottom-up figure is an upper bound because commercial credit (cap stays 0.8%) cannot be separated in C12.</li>
<li><b>Independent review.</b> A review of the regulatory facts found that RBA table C10 fees exclude GST while the 1.4% plan rate's basis was not stated. The fee basis is now stated for every amount, a GST sensitivity is shown (A$1,115, 2.5 times, if the 1.4% includes GST), and the decision is recorded in the decision log.</li>
</ul>
<h2>10. Recommendations</h2>{paras(section(read("memo.md"), "Three recommendations"))}
<h2>11. Limitations</h2>{paras(section(read("memo.md"), "Limitations"))}
<h2>12. Where everything is</h2>
<p>Repository: requirements, data dictionary, figure and source registers, decision log, process flows and user stories in <code>docs/</code>; DuckDB SQL in <code>sql/</code>; the Excel model in <code>model/</code>; Tableau and Power BI in <code>dashboards/</code>; the one-page memo in <code>docs/pdf/memo.pdf</code>.</p>"""

(OUT / "ba_pack.html").write_text(doc("RBA card surcharge reform: business analysis pack", p1 + p2 + p3 + p4 + p5), encoding="utf-8")

for n in ["memo", "ba_pack"]:
    to_pdf(OUT / f"{n}.html", OUT / f"{n}.pdf")
    print("wrote", OUT / f"{n}.pdf")
