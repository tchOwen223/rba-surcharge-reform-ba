"""
export_docs.py
Writes the text sheets of the Excel model to Markdown in docs/, so the
requirements, data dictionary, sources, figure register, user stories,
process flow and decision log read the same in GitHub and in the workbook.

Usage:  python python/export_docs.py
"""
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
WB = load_workbook(ROOT / "model" / "RBA_Cafe_Card_Cost_Model.xlsx")
DOCS = ROOT / "docs"


def cell(v):
    return "" if v is None else str(v).replace("|", "\\|").replace("\n", " ")


def table_from(ws, header_row, first_col=1, last_col=None, stop_blank=True, start=None):
    """Render a header row and the rows below it (until a blank first cell) as a Markdown table."""
    last_col = last_col or ws.max_column
    hdr = [cell(ws.cell(header_row, c).value) for c in range(first_col, last_col + 1)]
    while hdr and hdr[-1] == "":
        hdr.pop()
    n = len(hdr)
    out = ["| " + " | ".join(hdr) + " |", "|" + "---|" * n]
    r = header_row + 1
    while r <= ws.max_row:
        row = [cell(ws.cell(r, c).value) for c in range(first_col, first_col + n)]
        if stop_blank and row[0] == "" and all(x == "" for x in row):
            break
        out.append("| " + " | ".join(row) + " |")
        r += 1
    return "\n".join(out), r


def find_row(ws, text, col=1):
    for r in range(1, ws.max_row + 1):
        v = ws.cell(r, col).value
        if isinstance(v, str) and v.startswith(text):
            return r
    raise KeyError(text)


# ---------------------------------------------------------------- requirements
ws = WB["Requirements"]
parts = ["# Requirements", "", "Problem framing, stakeholders, business questions, requirements register, scope and data inventory. Source of truth: the `Requirements` sheet of the model.", ""]
parts += ["## A. Problem statement", "", ws.cell(find_row(ws, "A. Problem") + 1, 1).value, ""]
r = find_row(ws, "B. Stakeholders")
t, _ = table_from(ws, r + 1, last_col=7)
parts += ["## B. Stakeholders", "", t, ""]
r = find_row(ws, "C. Business questions")
t, _ = table_from(ws, r + 1, last_col=3)
parts += ["## C. Business questions", "", t, ""]
r = find_row(ws, "D. Requirements register")
t, _ = table_from(ws, r + 1, last_col=8)
parts += ["## D. Requirements register", "", t, ""]
r = find_row(ws, "E. Scope")
rows = []
rr = r + 2
while ws.cell(rr, 2).value:
    rows.append(f"| {cell(ws.cell(rr, 2).value)} | {cell(ws.cell(rr, 7).value)} |")
    rr += 1
parts += ["## E. Scope", "", "| In scope | Out of scope |", "|---|---|"] + rows + [""]
r = find_row(ws, "F. Assumptions")
rr = r + 1
parts += ["## F. Assumptions and constraints", ""]
while ws.cell(rr, 2).value:
    parts.append(f"- {ws.cell(rr, 2).value}")
    rr += 1
parts.append("")
r = find_row(ws, "G. Data inventory")
t, _ = table_from(ws, r + 1, last_col=8)
parts += ["## G. Data inventory", "", t, ""]
(DOCS / "requirements.md").write_text("\n".join(parts), encoding="utf-8")

# ---------------------------------------------------------------- simple sheets
for sheet, fname, title, intro, hdr_row in [
    ("Data_Dictionary", "data_dictionary.md", "Data dictionary",
     "Every field used in the SQL marts, the model and the dashboards. Evidence: FACT (RBA document), DERIVED (computed from RBA statistics), ASSUMPTION, OUTPUT.", 4),
    ("Sources", "sources.md", "Sources",
     "All accessed 1 December 2026 (Sydney). Section references use the HTML edition of the RBA Conclusions Paper.", 4),
    ("Figure_Register", "figure_register.md", "Figure register",
     "Every figure taken from RBA documents: value, location, effective date and how the model uses it.", 4),
    ("User_Stories", "user_stories.md", "User stories",
     "Product concept from memo recommendation 1: a merchant card-cost calculator for sales and onboarding teams. Priority uses MoSCoW.", 4),
    ("Decision_Log", "decision_log.md", "Decision log",
     "What was decided, why, and the evidence.", 4),
]:
    ws = WB[sheet]
    t, _ = table_from(ws, hdr_row)
    (DOCS / fname).write_text(f"# {title}\n\n{intro}\n\n{t}\n", encoding="utf-8")

# ---------------------------------------------------------------- process flows
ws = WB["Process_Flows"]
t, _ = table_from(ws, 4)
mermaid = """# Process flows: merchant card payment, as-is vs to-be

Steps marked * change after the reform. Diagrams render on GitHub (Mermaid).

## As-is (to 30 Sep 2026)

```mermaid
flowchart LR
    A[Customer taps card] --> B[Café POS adds 1-1.5% surcharge]
    B --> C[Acquirer charges MSF<br/>single-rate plan ~1.4%]
    C --> D[Interchange to card issuer<br/>credit cap 0.8%, debit 0.2%<br/>foreign cards uncapped]
    C --> E[Monthly statement:<br/>total fees, little detail]
    E --> F[Café owner questions fees<br/>or surcharge rules]
```

## To-be (from 1 Oct 2026; foreign cap and statements from 1 Apr 2027)

```mermaid
flowchart LR
    A[Customer taps card] --> B[*One all-in price<br/>no surcharge on eftpos, Mastercard, Visa]
    B --> C[*Acquirer MSF should fall<br/>if the saving is passed on]
    C --> D[*Interchange caps: credit 0.3%<br/>debit 8c or 0.16%, foreign 1.0%]
    C --> E[*Statement shows domestic vs foreign,<br/>card-present vs online]
    G[*Public data: acquirer MSF by 30 Oct 2026,<br/>pass-through by 30 Jan 2027] --> H
    E --> H[*Café compares its plan<br/>and reprices menu]
    H --> I[Provider touchpoints:<br/>cost calculator, plan review,<br/>statement explainer]
```

## Step table

"""
(DOCS / "process_flows.md").write_text(mermaid + t + "\n", encoding="utf-8")
print("docs written:", sorted(p.name for p in DOCS.glob("*.md")))
