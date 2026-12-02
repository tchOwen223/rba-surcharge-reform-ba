"""
build_workbook.py
Builds the Excel model  model/RBA_Cafe_Card_Cost_Model.xlsx  from:
  * data/processed/*.csv   (SQL outputs from run_pipeline.py)
  * data/raw/*.csv         (RBA snapshot, copied into raw_ sheets)
Every model number is a live formula that traces back to the Inputs sheet,
and every Input traces to a source ID (Sources sheet) or is labelled ASSUMPTION.

Usage:  python python/build_workbook.py
"""
from pathlib import Path
import csv
import datetime as dt

import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.chart.label import DataLabelList
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"
RAW = ROOT / "data" / "raw"
OUT = ROOT / "model" / "RBA_Cafe_Card_Cost_Model.xlsx"
SNAPSHOT = "2026-12-01"

# ---------------------------------------------------------------- styles
NAVY = "1F2A44"
TEAL = "0F766E"
INPUT_FILL = PatternFill("solid", fgColor="FFF4CC")     # editable assumption
FACT_FILL = PatternFill("solid", fgColor="E3EEF9")      # fact / derived from RBA
CALC_FILL = PatternFill("solid", fgColor="FFFFFF")
KPI_FILL = PatternFill("solid", fgColor="E7F5EF")
HEAD_FILL = PatternFill("solid", fgColor=NAVY)
SUB_FILL = PatternFill("solid", fgColor="EEF1F6")
WHITE_B = Font(bold=True, color="FFFFFF")
BOLD = Font(bold=True)
TITLE = Font(bold=True, size=15, color=NAVY)
H2 = Font(bold=True, size=12, color=TEAL)
NOTE = Font(italic=True, size=9, color="5B6475")
THIN = Side(style="thin", color="D0D5DD")
BOX = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
WRAP = Alignment(wrap_text=True, vertical="top")

PCT1 = "0.0%"
PCT2 = "0.00%"
PCT3 = "0.000%"
AUD0 = '"A$"#,##0;[Red]-"A$"#,##0'
AUD2 = '"A$"#,##0.00;[Red]-"A$"#,##0.00'


def title(ws, text, sub=None):
    ws["A1"] = text
    ws["A1"].font = TITLE
    if sub:
        ws["A2"] = sub
        ws["A2"].font = NOTE
    ws.sheet_view.showGridLines = False


def header(ws, row, labels, col=1):
    for i, lab in enumerate(labels):
        c = ws.cell(row=row, column=col + i, value=lab)
        c.font = WHITE_B
        c.fill = HEAD_FILL
        c.alignment = Alignment(wrap_text=True, vertical="center")
        c.border = BOX


def widths(ws, spec):
    for col, w in spec.items():
        ws.column_dimensions[col].width = w


def put(ws, row, values, col=1, fill=None, fmt=None, font=None, wrap=False, border=True):
    for i, v in enumerate(values):
        c = ws.cell(row=row, column=col + i, value=v)
        if fill:
            c.fill = fill
        if fmt and isinstance(fmt, dict) and (col + i) in fmt:
            c.number_format = fmt[col + i]
        if font:
            c.font = font
        if wrap:
            c.alignment = WRAP
        if border:
            c.border = BOX


def name(wb, nm, ref):
    wb.defined_names[nm] = DefinedName(nm, attr_text=ref)


def read(fname):
    return pd.read_csv(PROC / fname)


# ---------------------------------------------------------------- data
inputs = read("model_inputs.csv").set_index("input_id")
mix12 = read("card_mix_latest12.csv").iloc[0]
cm = read("card_mix_monthly.csv", ).copy()
cm["period_end"] = pd.to_datetime(cm["period_end"])
ifr = read("interchange_rates_sep2026.csv")
ifm = read("interchange_rates_model.csv")
c10 = read("msf_by_acquirer_sep2026.csv")
c10s = read("msf_small_merchant_summary.csv").iloc[0]
c3 = read("msf_by_card_quarterly.csv")
val = read("validation_national.csv")
sens = read("sensitivity_tornado.csv").sort_values("swing", ascending=False)

wb = Workbook()
wb.remove(wb.active)

# ===================================================================== README
ws = wb.create_sheet("README")
title(ws, "RBA card-surcharge removal: card-cost model for an illustrative Sydney café",
      f"Self-directed business analyst practice project · Public RBA data only (snapshot {SNAPSHOT}) · Not KPay data · Prepared by Owen · owentsai.me")
widths(ws, {"A": 34, "B": 100})
r = 4
ws.cell(r, 1, "Business question").font = H2; r += 1
put(ws, r, ["Main question", "From 1 Oct 2026 the RBA removes card surcharges on eftpos, Mastercard and Visa and lowers interchange caps. How does an illustrative Sydney café's annual card cost and profit change, and how should an SME payments provider's sales and partnership teams respond?"], wrap=True); r += 1
put(ws, r, ["Audience", "Sales and partnership leads at an SME payments provider (written with KPay Australia in mind)."], wrap=True); r += 2
ws.cell(r, 1, "Headline results (live from Model)").font = H2; r += 1
put(ws, r, ["Base café", '="A$"&TEXT(Model!B7,"#,##0")&" turnover, "&TEXT(Model!B8,"0%")&" card, "&TEXT(Model!B11,"0.0%")&" prior surcharge, "&TEXT(Model!B9,"0%")&" pass-through"'], wrap=True); r += 1
put(ws, r, ["Net annual change in card cost", '=TEXT(Model!B31,"A$#,##0;-A$#,##0")&" a year ("&TEXT(Model!B33,"A$0.00;-A$0.00")&" per card order)"'], fill=KPI_FILL); r += 1
put(ws, r, ["Price rise to keep profit unchanged", '=TEXT(Model!B34,"0.00%")&" on all sales"'], fill=KPI_FILL); r += 1
put(ws, r, ["Wholesale (interchange) saving", '=TEXT(Model!F20*100,"0.00")&" percentage points of card sales before pass-through"'], fill=KPI_FILL); r += 1
put(ws, r, ["27 core scenarios (1% surcharger)", '=TEXT(MIN(Scenarios!O5:O31),"A$#,##0")&" to "&TEXT(MAX(Scenarios!O5:O31),"A$#,##0")&" a year; price rise "&TEXT(MIN(Scenarios!Q5:Q31),"0.00%")&" to "&TEXT(MAX(Scenarios!Q5:Q31),"0.00%")'], fill=KPI_FILL); r += 1
put(ws, r, ["Most sensitive to", '=INDEX(Sensitivity!B32:B42,MATCH(1,Sensitivity!J32:J42,0))&", then "&INDEX(Sensitivity!B32:B42,MATCH(2,Sensitivity!J32:J42,0))'], fill=KPI_FILL); r += 1
put(ws, r, ["Plan review vs reform", '="Moving from a 1.4% single-rate plan to the median small-merchant MSF saves "&TEXT(Model!B41,"A$#,##0")&" a year, "&TEXT(Model!B43,"0.0")&"x the reform saving at full pass-through"'], fill=KPI_FILL); r += 2
ws.cell(r, 1, "How to use").font = H2; r += 1
for a, b in [
    ("1. Change assumptions", "Edit the yellow cells on Inputs (or the scenario grid values). Blue cells are RBA facts or values derived from RBA statistics; change them only with a new source."),
    ("2. Pick a scenario", "Model!B4 has a dropdown: BASE or any of the 27 core scenarios (T = turnover, C = card share, P = pass-through)."),
    ("3. Read results", "Model shows before vs after; Scenarios has all 27 plus a pivot-style heatmap; Sensitivity ranks every parameter (tornado)."),
    ("4. Trace a number", "Inputs column H gives the Source ID (Sources sheet); Data_Dictionary maps each field to an RBA Series ID; RBA_data holds the SQL outputs."),
]:
    put(ws, r, [a, b], wrap=True); r += 1
r += 1
ws.cell(r, 1, "Sheet map").font = H2; r += 1
for a, b in [
    ("Requirements", "Problem statement, stakeholders, business questions Q0-Q4, requirements register with acceptance criteria, scope, assumptions, data inventory"),
    ("Data_Dictionary", "Every field used: definition, unit, RBA Series ID or formula, evidence class"),
    ("Sources / Figure_Register", "Source IDs with section references; every figure from the RBA Conclusions Paper with location and effective date"),
    ("Inputs", "All model parameters with base / low / high, evidence class and source (named ranges in_*)"),
    ("Model", "Step-by-step calculation for one café: card mix, interchange saving, before vs after, KPIs, plan review"),
    ("Lookup", "Scenario key -> parameter set (XLOOKUP source for Model and Scenarios)"),
    ("Scenarios", "27 core scenarios = 3 turnover x 3 card share x 3 pass-through; SUMIFS heatmap (a pivot table is added in the Google Sheets version)"),
    ("Sensitivity", "One-at-a-time low/high test of 11 parameters with tornado chart"),
    ("RBA_data", "Statistics produced by the DuckDB SQL pipeline (sql/ folder): card mix trend, interchange rates, MSF by acquirer, national cross-check"),
    ("Memo / User_Stories / Process_Flows", "One-page recommendation memo, 5 user stories with acceptance criteria, as-is and to-be merchant payment flow"),
    ("Decision_Log", "What was decided, why, and the evidence"),
    ("raw_*", f"RBA statistical tables C1.1, C2.1, C3, C10, C12 exactly as published, frozen as a values snapshot on {SNAPSHOT}"),
]:
    put(ws, r, [a, b], wrap=True); r += 1
r += 1
ws.cell(r, 1, "Colour key").font = H2; r += 1
put(ws, r, ["Yellow", "Editable assumption"], fill=INPUT_FILL); r += 1
put(ws, r, ["Blue", "RBA fact or value derived from RBA statistics"], fill=FACT_FILL); r += 1
put(ws, r, ["Green", "Key output"], fill=KPI_FILL); r += 2
ws.cell(r, 1, "Limitations").font = H2; r += 1
for t in [
    "Public, aggregate data only. Interchange 'before' rates are network averages across all merchants (RBA C12), so the base case understates savings for small merchants that pay near the old caps; the high case uses the old caps.",
    "Steady-state annual view with every cap in force (domestic caps 1 Oct 2026, foreign-card cap 1 Apr 2027). No change in customer behaviour, card mix or volumes after surcharges end.",
    "Consumer credit only (commercial credit keeps its 0.8% cap); debit modelled ad valorem; American Express and other unregulated networks excluded.",
    "Card mix is national (value acquired in Australia, last 12 months); a specific café may differ, which is why mix is tested in Sensitivity.",
    "Fee basis: all amounts exclude GST. The café's 1.4% single-rate plan is taken as an MSF excluding GST, the same basis as RBA table C10 (net of rebates and GST, excludes terminal hire). If the 1.4% includes GST, the plan-review saving is about A$1,115 a year (2.5 times the reform saving) instead of A$1,688. The fee on the surcharge itself (about A$63 a year) is left out.",
]:
    put(ws, r, ["", t], wrap=True); r += 1

# ================================================================ Requirements
ws = wb.create_sheet("Requirements")
title(ws, "Requirements", "Problem framing, stakeholders, questions, requirements register, scope and data inventory")
widths(ws, {"A": 14, "B": 46, "C": 18, "D": 12, "E": 12, "F": 20, "G": 58, "H": 30})
r = 4
ws.cell(r, 1, "A. Problem statement").font = H2; r += 1
ws.cell(r, 1, "Sales and partnership leads at an SME payments provider need to know, before merchant conversations in Q4 2026 and Q1 2027, how the RBA's removal of card surcharges (1 Oct 2026) and lower interchange caps change a small café's annual card cost and margin, so they can decide which merchants to approach first and how to explain the new pricing.").alignment = WRAP
ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=8)
ws.row_dimensions[r].height = 48; r += 2
ws.cell(r, 1, "B. Stakeholders").font = H2; r += 1
header(ws, r, ["Stakeholder", "What they care about", "Impact of the reform", "Influence", "Interest", "Source", "Decision this analysis supports", ""]); r += 1
for row in [
    ["Payments provider sales & partnership leads (primary reader)", "Win and keep SME merchants; explain pricing simply", "Must re-explain pricing; 'zero-cost' plans that relied on surcharging stop working; new public fee data", "High", "High", "S01 Ch.6, S03 s8.3", "Which merchants to prioritise; what to say; how to use transparency"],
    ["Sydney café owner", "Margin, simple pricing, fewer complaints at the till", "Loses surcharge revenue if it surcharged; small interchange saving if passed on", "Low", "High", "S03 s8.3", "Whether to raise prices, review plan or switch provider"],
    ["Consumers", "Final price, no surprise fees", "No surcharge on designated cards; advertised prices may rise at surchargers", "Low", "Medium", "S02, S03 s8.3", "None directly (context for merchant messaging)"],
    ["Acquirers / PSPs", "Margin, implementation cost, pass-through scrutiny", "~A$25m industry cost; must publish MSF and pass-through", "Medium", "High", "S02, S03 Table 10", "Repricing and pass-through communication"],
    ["Card networks and issuers", "Interchange revenue, scheme fees", "Issuer interchange revenue down ~A$660m a year", "High", "High", "S03 s8.3", "Context only"],
    ["RBA (Payments System Board)", "Efficiency, competition, pass-through", "Requires acquirer pass-through to be made public by 30 Jan 2027 and monitors it", "High", "High", "S02, S01 Ch.6", "Context: regulatory pressure on full pass-through"],
]:
    put(ws, r, row, wrap=True); ws.row_dimensions[r].height = 45; r += 1
r += 1
ws.cell(r, 1, "C. Business questions").font = H2; r += 1
header(ws, r, ["ID", "Question", "Answered in", "", "", "", "", ""]); r += 1
for row in [
    ["Q0", "After surcharges end, how do an illustrative Sydney café's card costs and profit change, and how should a payments provider respond?", "Memo, Model"],
    ["Q1", "How much does annual card cost (net of surcharge previously collected) change before vs after the reform?", "Model s3-4, Scenarios"],
    ["Q2", "How sensitive is the result to turnover, card share, debit/credit/foreign mix and interchange pass-through?", "Scenarios, Sensitivity"],
    ["Q3", "What price rise keeps the café's profit unchanged?", "Model B34, Scenarios col Q"],
    ["Q4", "Which merchants should a provider approach first, and with what message?", "Memo, User_Stories"],
]:
    put(ws, r, row, wrap=True); r += 1
r += 1
ws.cell(r, 1, "D. Requirements register").font = H2; r += 1
header(ws, r, ["REQ ID", "Requirement", "Type", "Priority", "Question", "Source", "Acceptance criteria", "Status / evidence"]); r += 1
for row in [
    ["REQ-01", "Calculate the café's annual net card cost (MSF less surcharge collected) before and after the reform, and the change", "Functional", "Must", "Q1", "S00 s2, s5.1", "Model shows before, after and change; changing any yellow Input updates every output with no manual step", "Done: Model rows 24-31"],
    ["REQ-02", "Run exactly 27 core scenarios (3 turnover x 3 card share x 3 pass-through)", "Functional", "Must", "Q2", "S00 s5.1", "Scenarios has 27 rows, each with a unique key; results match the SQL engine (sql/05) to the cent", "Done: Scenarios A5:R31; check in Decision_Log"],
    ["REQ-03", "Show the effect of each parameter from low to high (tornado)", "Functional", "Must", "Q2", "S00 s5.1", "11 parameters ranked by swing; chart updates with Inputs", "Done: Sensitivity"],
    ["REQ-04", "Calculate the price rise that keeps profit unchanged", "Functional", "Must", "Q3", "S00 s2", "Formula allows for MSF on the extra card revenue; shown for base and all 27 scenarios", "Done: Model B34, Scenarios Q"],
    ["REQ-05", "Use RBA caps, dates and fee data with a source and location for every figure; label every other input as an assumption", "Data", "Must", "All", "S00 s3.2, s10", "Every Input has an evidence class and Source ID; Figure_Register has location and effective date for each RBA figure", "Done: Inputs H, Figure_Register"],
    ["REQ-06", "Derive card mix, foreign-card share and effective interchange rates from RBA statistics with SQL", "Data", "Must", "Q2", "S00 s5.2", "SQL reruns from raw CSV; uses at least one JOIN, GROUP BY and window function; outputs exported to CSV", "Done: sql/01-06, RBA_data"],
    ["REQ-07", "Cross-check the bottom-up interchange saving against the RBA's national estimate", "Non-functional", "Should", "Q1", "S02", "Bottom-up estimate within +/-25% of the RBA's ~A$910m a year, with the gap explained", "Done: RBA_data validation (A$1.07bn upper bound, +18%)"],
    ["REQ-08", "Provide dashboard-ready data for Tableau Public and Power BI", "Non-functional", "Must", "Q2", "S00 s5.3, s5.4", "Tidy CSV with one row per scenario and one row per month; build steps documented", "Done: dashboards/ folder"],
    ["REQ-09", "One-page memo with one-line answer, three numbers, three recommendations, limitations", "Business", "Must", "Q0, Q4", "S00 s5.5", "Fits one A4 page; every number traceable to Model or RBA_data", "Done: Memo"],
    ["REQ-10", "Five user stories with acceptance criteria for a merchant card-cost calculator", "Business", "Must", "Q4", "S00 s5.6", "5 stories in As a / I want / so that form, each with testable Given/When/Then criteria", "Done: User_Stories"],
]:
    put(ws, r, row, wrap=True); ws.row_dimensions[r].height = 48; r += 1
r += 1
ws.cell(r, 1, "E. Scope").font = H2; r += 1
header(ws, r, ["", "In scope", "", "", "", "", "Out of scope", ""]); r += 1
for a, b in [
    ("Illustrative small Sydney café, card-present sales, single-rate plan", "Merchant-specific pricing quotes or any KPay internal data"),
    ("eftpos, Mastercard and Visa (designated networks); domestic and foreign-issued cards", "American Express, BNPL, mobile-wallet fees (RBA's next review, mid-2026)"),
    ("Annual steady state with all caps in force; 27 scenarios + sensitivity", "Customer behaviour change (cash shift, demand response to price rises)"),
    ("Recommendations for sales, partnership and onboarding teams", "Legal advice on pricing displays (ACCC guidance applies)"),
]:
    ws.cell(r, 2, a).alignment = WRAP
    ws.cell(r, 7, b).alignment = WRAP
    ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=6)
    ws.row_dimensions[r].height = 30
    r += 1
r += 1
ws.cell(r, 1, "F. Assumptions and constraints").font = H2; r += 1
for t in [
    "Public data only; no figure is invented. Model inputs without a published source are labelled ASSUMPTION on Inputs and tested in Sensitivity.",
    "The café is on a single-rate plan (81% of small merchants are on single-rate or blended plans, S01 Ch.6); pass-through of interchange cuts depends on the provider.",
    "Surcharge revenue is lost after 1 Oct 2026 unless prices change; the café is assumed to keep volumes when it raises prices.",
    "Interchange 'before' = Sep-2026 quarter network averages (first C12 release), the last full quarter before the new caps.",
]:
    ws.cell(r, 1, "•"); ws.cell(r, 2, t).alignment = WRAP
    ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=8)
    ws.row_dimensions[r].height = 30
    r += 1
r += 1
ws.cell(r, 1, "G. Data inventory").font = H2; r += 1
header(ws, r, ["Sheet", "Grain (one row =)", "Frequency", "First", "Latest", "Main units", "Why it matters", "Source"]); r += 1
for row in [
    ["raw_C1.1_credit", "Month, all series as columns", "Monthly", "1985-01", "2026-09", "'000 / A$m", "Credit purchases and credit value acquired in Australia incl. foreign-issued cards: card mix", "S08"],
    ["raw_C2.1_debit", "Month, all series as columns", "Monthly", "1994-05", "2026-09", "million / A$m", "Debit purchases and debit value acquired in Australia incl. foreign-issued cards: card mix", "S09"],
    ["raw_C3_merchant_fees", "Quarter, card type as columns", "Quarterly", "2003-03", "2026-09", "% of value", "Average MSF by card type: context and trend", "S10"],
    ["raw_C10_acquirer_MSF", "Quarter x large acquirer", "Quarterly", "2026-09", "2026-09", "% of value", "MSF by merchant size (small/medium) per acquirer: small-café benchmark and spread", "S11"],
    ["raw_C12_IF_Visa", "Quarter, series as columns", "Quarterly", "2026-09", "2026-09", "A$'000 / '000", "Interchange fees, value and number by card type and channel: effective rates", "S12"],
    ["raw_C12_IF_Mastercard", "Quarter, series as columns", "Quarterly", "2026-09", "2026-09", "A$'000 / '000", "As above for Mastercard", "S13"],
    ["raw_C12_IF_eftpos", "Quarter, series as columns", "Quarterly", "2026-09", "2026-09", "A$'000 / '000", "As above for eftpos (debit only)", "S14"],
]:
    put(ws, r, row, wrap=True); ws.row_dimensions[r].height = 30; r += 1
ws.freeze_panes = "A4"

# ============================================================== Data_Dictionary
ws = wb.create_sheet("Data_Dictionary")
title(ws, "Data dictionary", "Every field used in the SQL marts, model and dashboards. Evidence: FACT (RBA document), DERIVED (computed from RBA statistics), ASSUMPTION, OUTPUT")
widths(ws, {"A": 30, "B": 26, "C": 56, "D": 12, "E": 44, "F": 12, "G": 14})
header(ws, 4, ["Field", "Table / sheet", "Definition", "Unit", "RBA Series ID / formula", "Evidence", "Used by"])
dd = [
    ["period_end", "card_mix_monthly", "Last day of the month (or quarter) the observation covers", "date", "Column A of raw tables", "FACT", "REQ-06"],
    ["credit_purchases_value_m", "card_mix_monthly", "Value of credit and charge card purchases by Australian-issued cards", "A$ million", "CCCCSTPV (C1.1)", "FACT", "Trend view"],
    ["credit_purchases_number_m", "card_mix_monthly", "Number of credit and charge card purchases", "million", "CCCCSTPN (C1.1, '000 / 1000)", "FACT", "Trend view"],
    ["debit_purchases_value_m", "card_mix_monthly", "Value of debit card purchases by Australian-issued cards", "A$ million", "CDCPTTV (C2.1)", "FACT", "Trend view"],
    ["debit_purchases_number_m", "card_mix_monthly", "Number of debit card purchases", "million", "CDCPTTN (C2.1)", "FACT", "Trend view"],
    ["debit_share_value", "card_mix_monthly", "Debit share of debit + credit purchase value", "share", "CDCPTTV / (CDCPTTV + CCCCSTPV)", "DERIVED", "Tableau trend"],
    ["debit_share_value_ma12", "card_mix_monthly", "12-month moving average of debit share (window function)", "share", "AVG() OVER (ORDER BY month ROWS 11 PRECEDING)", "DERIVED", "Tableau trend"],
    ["debit_share_value_yoy", "card_mix_monthly", "Change in debit share vs same month last year", "pp (share)", "LAG(debit_share_value, 12)", "DERIVED", "Trend view"],
    ["avg_ticket_debit / _credit", "card_mix_monthly", "Average purchase value per transaction", "A$", "value / number", "DERIVED", "Context"],
    ["foreign_share_acquired_value", "card_mix_monthly", "Share of value acquired in Australia that is on overseas-issued cards", "share", "(CCAQTFV + CDAQTICV) / (CCAQTTV + CDAQTTV)", "DERIVED", "P06"],
    ["mix_domestic_debit / _credit / mix_foreign", "card_mix_latest12", "Card mix of value acquired in Australia, last 12 months", "share", "C1.1 CCAQTTV, CCAQTFV; C2.1 CDAQTTV, CDAQTICV", "DERIVED", "P04-P06"],
    ["effective_if_rate", "interchange_rates", "Interchange fees / transaction value, by network, origin, card type, channel", "share", "C12: CIC* / CTV* (e.g. CICVDCCP / CTVVDCCP)", "DERIVED", "P09, P11, P13"],
    ["if_cents_per_txn", "interchange_rates", "Interchange fees per transaction", "cents", "C12: CIC* / CTN*", "DERIVED", "Context"],
    ["msf_small_total", "msf_by_acquirer", "Total merchant service fees for small merchants, per large acquirer", "share", "CMSFSTOT (C10)", "FACT", "P08 high, P16"],
    ["msf_small_cp_debit / _credit", "msf_by_acquirer", "Small-merchant MSF on domestic card-present debit / credit", "share", "CMSFSDPDD / CMSFSDPDC (C10)", "FACT", "Context"],
    ["small_median", "msf_small_merchant_summary", "Median of msf_small_total across reporting acquirers", "share", "QUANTILE_CONT(0.5)", "DERIVED", "P16, plan review"],
    ["msf_visa_credit etc.", "msf_by_card_quarterly", "Average MSF by card type, all merchants", "share", "CMFVCMS, CMFMCMS, CMFEPMS, CMFVDMS ... (C3)", "FACT", "Context"],
    ["turnover", "Inputs P01 / scenarios", "Café annual sales incl. GST", "A$", "Assumption (brief s3.3)", "ASSUMPTION", "Model"],
    ["card_share", "Inputs P02 / scenarios", "Share of sales paid by card", "share", "Assumption", "ASSUMPTION", "Model"],
    ["surcharge", "Inputs P07", "Surcharge the café added to card payments before 1 Oct 2026", "share of card sales", "Assumption (0 / 1 / 1.5%)", "ASSUMPTION", "Model"],
    ["msf_before", "Inputs P08", "Café's merchant service fee rate on a single-rate plan, excluding GST (same basis as C10)", "share", "1.4%, inside the C10 range (Checkout.com 1.38%, Worldpay 1.46%, Square 1.47%); S01 Ch.6 gives about 1.4% as a small single-rate cost of acceptance, which can include terminal rental", "ASSUMPTION", "Model"],
    ["cap_credit / cap_debit / cap_foreign", "Inputs P10, P12, P14", "New interchange caps", "share", "S01 Ch.3; S03 Table 10", "FACT", "Model"],
    ["pass_through", "Inputs P15 / scenarios", "Share of the interchange saving the provider passes to the café", "share", "Assumption (0 / 50 / 100%)", "ASSUMPTION", "Model"],
    ["card_sales", "Model / scenarios", "turnover x card_share", "A$", "Formula", "OUTPUT", "REQ-01"],
    ["wholesale_saving_rate", "Model F20 / scenarios", "Sum over card types of mix x max(0, IF before - new cap)", "share of card sales", "Formula", "OUTPUT", "REQ-01"],
    ["msf_after", "Model C24 / scenarios", "msf_before - pass_through x wholesale_saving_rate", "share", "Formula", "OUTPUT", "REQ-01"],
    ["net_card_cost_before", "Model B27 / scenarios", "card_sales x msf_before - card_sales x surcharge", "A$ a year", "Formula", "OUTPUT", "REQ-01"],
    ["net_card_cost_after", "Model C27 / scenarios", "card_sales x msf_after (no surcharge)", "A$ a year", "Formula", "OUTPUT", "REQ-01"],
    ["net_change_annual", "Model B31 / scenarios", "net_card_cost_after - net_card_cost_before", "A$ a year", "Formula", "OUTPUT", "REQ-01, REQ-02"],
    ["price_change_required", "Model B34 / scenarios", "net_change / (turnover x (1 - card_share x msf_after))", "share of prices", "Formula", "OUTPUT", "REQ-04"],
    ["change_per_card_order", "Model B33 / scenarios", "net_change / (card_sales / avg_ticket)", "A$ per order", "Formula", "OUTPUT", "Memo"],
    ["scenario_key", "Lookup / scenarios", "T{turnover level}-C{card level}-P{pass-through level}, levels 1-3", "text", "Lookup sheet", "OUTPUT", "REQ-02"],
]
for i, row in enumerate(dd):
    put(ws, 5 + i, row, wrap=True)
ws.freeze_panes = "A5"

# ===================================================================== Sources
ws = wb.create_sheet("Sources")
title(ws, "Sources", f"All accessed {SNAPSHOT} (Sydney). Section references use the HTML edition of the Conclusions Paper (chapter / section / table).")
widths(ws, {"A": 6, "B": 14, "C": 48, "D": 40, "E": 60, "F": 36, "G": 12, "H": 16})
header(ws, 4, ["ID", "Type", "Source", "Used for", "URL", "Location used", "Accessed", "Status"])
base_url = "https://www.rba.gov.au/payments-and-infrastructure/review-of-retail-payments-regulation/2026-03/conclusions-paper/"
src = [
    ["S00", "Project brief", "Project brief (internal planning document, 1 Dec 2026)", "Questions, deliverables, scenario values, rules", "(internal)", "s2, s3.3, s5", SNAPSHOT, "Internal"],
    ["S01", "RBA paper", "RBA, Review of Merchant Card Payment Costs and Surcharging: Conclusions Paper (March 2026)", "Caps before/after, merchant fee levels, card mix at merchant level", base_url, "Ch.2 Surcharging; Ch.3 Interchange Fees (Table 2, summary box); Ch.6 Competition in Card Acquiring Services", SNAPSHOT, "Verified"],
    ["S02", "RBA paper", "Conclusions Paper: Executive Summary", "Decisions, A$910m saving, A$1.8bn/A$1.6bn surcharges, A$25m PSP cost", base_url + "executive-summary.html", "Surcharging; Interchange fees; Expected impacts", SNAPSHOT, "Verified"],
    ["S03", "RBA paper", "Conclusions Paper: 8. Impact and Implementation", "Effective dates (Table 10), stakeholder impacts, A$660m issuer revenue", base_url + "impact-and-implementation.html", "s8.1 policies 1-13; s8.2 Table 10; s8.3", SNAPSHOT, "Verified"],
    ["S05", "RBA FAQ", "Conclusions Paper: FAQs", "Discounts still allowed; dates for merchants", base_url + "faqs/index.html", "Q&A on discounts and timing", SNAPSHOT, "Verified"],
    ["S06", "RBA data", "RBA statistical tables: Payments System", "Download page for C tables", "https://www.rba.gov.au/statistics/tables/#payments-system", "C1.1, C2.1, C3, C10, C12", SNAPSHOT, "Verified"],
    ["S08", "RBA data", "C1.1 Credit and Charge Cards: Original Series: Aggregate Data", "Credit purchases; value acquired in Australia incl. overseas-issued", "https://www.rba.gov.au/statistics/tables/csv/c1.1-aggregate.csv", "CCCCSTPN, CCCCSTPV, CCAQTTV, CCAQTFV", SNAPSHOT, "Snapshot"],
    ["S09", "RBA data", "C2.1 Debit Cards: Original Series", "Debit purchases; value acquired in Australia incl. overseas-issued", "https://www.rba.gov.au/statistics/tables/csv/c2.1-aggregate.csv", "CDCPTTN, CDCPTTV, CDAQTTV, CDAQTICV", SNAPSHOT, "Snapshot"],
    ["S10", "RBA data", "C3 Average Merchant Fees for Debit, Credit and Charge Cards", "MSF by card type, quarterly", "https://www.rba.gov.au/statistics/tables/csv/c3-data.csv", "CMF* series", SNAPSHOT, "Snapshot"],
    ["S11", "RBA data", "C10 Large Acquirer Merchant Service Fees", "MSF by acquirer and merchant size, Sep-2026 quarter (first release)", "https://www.rba.gov.au/statistics/tables/csv/c10-data.csv", "CMSFSTOT, CMSFATOT, CMSFS*", SNAPSHOT, "Snapshot"],
    ["S12", "RBA data", "C12 Interchange Fees: Visa", "Effective interchange by card type and channel", "https://www.rba.gov.au/statistics/tables/csv/c12-interchange-fees---visa.csv", "CICV*, CTVV*, CTNV*", SNAPSHOT, "Snapshot"],
    ["S13", "RBA data", "C12 Interchange Fees: Mastercard", "As above", "https://www.rba.gov.au/statistics/tables/csv/c12-interchange-fees---mastercard.csv", "CICM*, CTVM*, CTNM*", SNAPSHOT, "Snapshot"],
    ["S14", "RBA data", "C12 Interchange Fees: eftpos", "As above (debit)", "https://www.rba.gov.au/statistics/tables/csv/c12-interchange-fees---eftpos.csv", "CICE*, CTVE*, CTNE*", SNAPSHOT, "Snapshot"],
    ["S16", "Job ad", "KPay Group: Business Analyst Intern (LinkedIn)", "Skills the project demonstrates", "https://www.linkedin.com/jobs/view/4496310185/", "Role requirements", SNAPSHOT, "Context"],
]
for i, row in enumerate(src):
    put(ws, 5 + i, row, wrap=True)
    ws.row_dimensions[5 + i].height = 42
ws.freeze_panes = "A5"

# ============================================================== Figure_Register
ws = wb.create_sheet("Figure_Register")
title(ws, "Figure register", "Every figure taken from RBA documents: value, where it is, when it applies, and how the model uses it")
widths(ws, {"A": 6, "B": 44, "C": 22, "D": 30, "E": 8, "F": 40, "G": 16, "H": 30})
header(ws, 4, ["ID", "Figure", "Value", "Model use", "Source", "Location", "Effective", "Status / note"])
figs = [
    ["F01", "New debit & prepaid interchange cap (domestic)", "8c or 0.16%; benchmark 8c retained", "After case (P12)", "S01", "Ch.3 summary of decision; s8.1 Policy 4", "1 Oct 2026", "FACT. Halved vs Consultation Paper proposal (6c / 0.12%)"],
    ["F02", "New consumer credit interchange cap (domestic)", "0.3%; benchmark abolished", "After case (P10)", "S01", "Ch.3 summary; s8.1 Policy 2", "1 Oct 2026", "FACT. Commercial credit stays 0.8% (Policy 3)"],
    ["F03", "Old debit & prepaid cap", "10c or 0.2%; benchmark 8c", "Before case, high value of P11", "S01", "Ch.3 s3.2 Table 2", "to 30 Sep 2026", "FACT"],
    ["F04", "Old credit cap", "0.8%; benchmark 0.5%", "Before case, high value of P09", "S01", "Ch.3 s3.2 Table 2", "to 30 Sep 2026", "FACT"],
    ["F05", "Foreign-issued card interchange cap", "1.0% (previously unregulated)", "After case (P14)", "S01", "Ch.3 summary; s8.1 Policy 5; Table 10", "1 Apr 2027", "FACT"],
    ["F06", "Average card cost by merchant type (cost of acceptance, can include terminal rental; GST basis not stated)", "Small single-rate 1.4%; small unblended 0.9%; large 0.6%", "Before MSF (P08), plan review", "S01", "Ch.6, text with Graph 11", "2024/25 data", "FACT"],
    ["F06b", "Small-merchant MSF across 12 large acquirers", "0.79% to 1.47%, median 1.03%", "P08 high, P16", "S11", "C10, CMSFSTOT, Sep-2026 qtr", "Jul-Sep 2026", "DERIVED (SQL 03)"],
    ["F07", "Savings and costs", "Merchants ~A$910m a year lower wholesale costs; issuers -A$660m a year; PSP cost ~A$25m", "Memo context; cross-check (REQ-07)", "S02, S03", "Exec Summary; s8.3", "annual", "FACT"],
    ["F08", "Transparency dates", "Acquirer MSF published by 30 Oct 2026; pass-through by 30 Jan 2027; richer merchant statements from 1 Apr 2027", "Recommendations", "S03", "s8.2 Table 10", "see value", "FACT"],
    ["F09", "Pre-ban surcharge level", "Not published in the Conclusions Paper", "P07 = 1.0% base, 0% and 1.5% tested", "S00", "Brief s3.3", "n/a", "ASSUMPTION: these sources do not give a representative pre-ban rate for Sydney cafés; RBA gives 16% of merchants surcharging, A$1.8bn total"],
    ["F10", "Debit : credit : foreign mix (card value acquired in Australia)", "59.7% : 37.1% : 3.2% (12 months to Sep 2026)", "P04-P06", "S08, S09", "C1.1 / C2.1 acquired series", "Oct-25 to Sep-26", "DERIVED (SQL 02); replaces the brief's placeholder 60 : 35 : 5"],
    ["F11", "Merchants that surcharge", "16% of merchants (2024/25); 85% of small and 89% of large merchants do not", "P07 low case, targeting", "S01, S03", "Ch.2; s8.3", "2024/25", "FACT"],
    ["F12", "Surcharges paid", "A$1.8bn a year in total, A$1.6bn by consumers", "Memo context", "S02", "Exec Summary", "annual", "FACT"],
    ["F13", "Small merchants on unblended plans", "19%", "Assumption that the café is on a single-rate plan", "S01", "Ch.6", "2024/25", "FACT"],
    ["F14", "Merchant-level debit share of card payments", "66.1% (non-surcharging) vs 67.8% (surcharging)", "P05 low value", "S01", "Ch.2", "2024/25", "FACT"],
    ["F15", "Foreign-issued cards", "~3% of card transactions, ~20% of interchange paid by merchants", "P06 context", "S01", "Ch.3 s3.3", "recent", "FACT"],
    ["F16", "Weighted-average domestic debit interchange", "~6 cents per transaction", "P11 base (debit saving ~0)", "S01", "Ch.3 s3.2", "recent", "FACT"],
    ["F17", "Debit vs credit interchange gap", "From 0.4pp to ~0.25pp", "Memo context", "S03", "s8.3 consumers", "after reform", "FACT"],
]
for i, row in enumerate(figs):
    put(ws, 5 + i, row, wrap=True)
    ws.row_dimensions[5 + i].height = 42
ws.freeze_panes = "A5"

# ================================================================== RBA_data
wsd = wb.create_sheet("RBA_data")
title(wsd, "RBA_data: outputs of the DuckDB SQL pipeline (sql/01-06)",
      "Values exported from DuckDB to data/processed/*.csv and pasted here. Inputs links to these cells, so the lineage is raw_ -> SQL -> RBA_data -> Inputs -> Model.")
widths(wsd, {"A": 34, "B": 15, "C": 15, "D": 15, "E": 15, "F": 15, "G": 15, "H": 15, "I": 15, "J": 4, "K": 42, "L": 14, "M": 14, "N": 14, "O": 14, "P": 14, "Q": 14})
# block 1: card mix used by the model
wsd["A4"] = "1. Card mix, value acquired in Australia (mart_card_mix_latest12)"; wsd["A4"].font = H2
put(wsd, 5, ["Period", f"{pd.to_datetime(mix12.from_month):%b-%Y} to {pd.to_datetime(mix12.to_month):%b-%Y}"])
put(wsd, 6, ["Domestic debit share", float(mix12.mix_domestic_debit)], fill=FACT_FILL, fmt={2: PCT2})
put(wsd, 7, ["Domestic credit share", float(mix12.mix_domestic_credit)], fill=FACT_FILL, fmt={2: PCT2})
put(wsd, 8, ["Foreign-issued share", float(mix12.mix_foreign)], fill=FACT_FILL, fmt={2: PCT2})
put(wsd, 9, ["Value acquired, 12 months (A$m)", float(mix12.acquired_value_12m_m)], fmt={2: "#,##0"})
# block 2: model interchange rates
wsd["A11"] = "2. Effective card-present interchange, Sep-2026 qtr (mart_if_rates_model)"; wsd["A11"].font = H2
header(wsd, 12, ["Card origin / type", "Effective IF", "Value A$bn pa"])
rr = 13
ifrow = {}
for _, x in ifm.iterrows():
    lab = f"{x.card_origin} {x.card_type}"
    put(wsd, rr, [lab, float(x.effective_if_rate_cp), float(x.annualised_value_bn)], fill=FACT_FILL, fmt={2: PCT3, 3: "#,##0.0"})
    ifrow[(x.card_origin, x.card_type)] = rr
    rr += 1
put(wsd, rr, ["International (debit + credit, value-weighted)",
              f"=SUMPRODUCT(B{ifrow[('International','Credit')]}:B{ifrow[('International','Debit & prepaid')]},C{ifrow[('International','Credit')]}:C{ifrow[('International','Debit & prepaid')]})/SUM(C{ifrow[('International','Credit')]}:C{ifrow[('International','Debit & prepaid')]})", ""],
    fill=FACT_FILL, fmt={2: PCT3})
intl_row = rr
rr += 2
# block 3: C10 small merchant summary
wsd[f"A{rr}"] = "3. Small-merchant MSF across large acquirers, Sep-2026 qtr (mart_small_merchant_msf_summary)"; wsd[f"A{rr}"].font = H2; rr += 1
c10_rows = {}
for lab, key in [("Acquirers reporting", "acquirers_reporting_small"), ("Minimum", "small_min"), ("Median", "small_median"),
                 ("Mean", "small_mean"), ("Maximum", "small_max"), ("Spread (max - min)", "small_spread"),
                 ("All direct merchants, median", "all_direct_median")]:
    v = float(c10s[key])
    put(wsd, rr, [lab, v], fill=FACT_FILL, fmt={2: ("0" if key.startswith("acq") else PCT2)})
    c10_rows[key] = rr
    rr += 1
rr += 1
# block 4: national cross-check
wsd[f"A{rr}"] = "4. Cross-check: apply new caps to all C12 transactions (validation_national)"; wsd[f"A{rr}"].font = H2; rr += 1
header(wsd, rr, ["Card origin / type", "Value A$bn pa", "Avg IF before", "Saving A$m pa"]); rr += 1
v0 = rr
for _, x in val.iterrows():
    put(wsd, rr, [f"{x.card_origin} {x.card_type}", float(x.value_bn_pa), float(x.avg_if_rate_before), float(x.est_saving_m_pa)],
        fmt={2: "#,##0.0", 3: PCT3, 4: "#,##0"})
    rr += 1
put(wsd, rr, ["Total (upper bound)", f"=SUM(B{v0}:B{rr-1})", "", f"=SUM(D{v0}:D{rr-1})"], font=BOLD, fmt={2: "#,##0.0", 4: "#,##0"}); tot_row = rr; rr += 1
put(wsd, rr, ["RBA estimate (S02)", "", "", 910], fmt={4: "#,##0"}); rba_row = rr; rr += 1
put(wsd, rr, ["Gap vs RBA", "", "", f"=D{tot_row}/D{rba_row}-1"], font=BOLD, fmt={4: PCT1}); rr += 1
wsd.cell(rr, 1, "Gap explained: bottom-up assumes every rate above a cap falls to the cap and includes commercial credit, whose cap stays 0.8%, so it is an upper bound.").font = NOTE
rr += 2
# block 5: C10 by acquirer
wsd[f"A{rr}"] = "5. MSF by large acquirer, Sep-2026 qtr (mart_small_merchant_msf, C10)"; wsd[f"A{rr}"].font = H2; rr += 1
header(wsd, rr, ["Acquirer", "All direct", "Small total", "Medium total", "Small CP debit", "Small CP credit", "Small intl credit"]); rr += 1
c10_first = rr
for _, x in c10.sort_values("msf_small_total", ascending=True, na_position="first").iterrows():
    vals = [x.acquirer] + [None if pd.isna(x[k]) else float(x[k]) for k in
                           ["msf_all_direct_total", "msf_small_total", "msf_medium_total", "msf_small_cp_debit", "msf_small_cp_credit", "msf_small_intl_credit"]]
    put(wsd, rr, vals, fmt={i: PCT2 for i in range(2, 8)})
    rr += 1
c10_last = rr - 1
wsd.cell(rr, 1, "Zero = acquirer reports no small merchants in that category. Blank = not reported.").font = NOTE
rr += 2
# block 6: effective interchange detail
wsd[f"A{rr}"] = "6. Effective interchange by network, Sep-2026 qtr (mart_interchange_rates, C12)"; wsd[f"A{rr}"].font = H2; rr += 1
header(wsd, rr, ["Network", "Origin", "Card type", "Channel", "Effective IF", "Cents per txn", "Avg ticket A$", "Value A$'000"]); rr += 1
for _, x in ifr.iterrows():
    put(wsd, rr, [x.network, x.card_origin, x.card_type, x.channel, float(x.effective_if_rate), float(x.if_cents_per_txn), float(x.avg_ticket), float(x.transaction_value_k)],
        fmt={5: PCT3, 6: "0.0", 7: "#,##0.00", 8: "#,##0"})
    rr += 1
# block 7 (right side): debit share trend, September each year + last 60 months
wsd["K4"] = "7. Debit share of card purchase value, September each year (mart_card_mix_monthly)"; wsd["K4"].font = H2
header(wsd, 5, ["September", "Debit share", "12m avg", "Avg ticket debit", "Avg ticket credit"], col=11)
sept = cm[cm.period_end.dt.month == 9].sort_values("period_end")
rs = 6
for _, x in sept.iterrows():
    put(wsd, rs, [int(x.period_end.year), float(x.debit_share_value), None if pd.isna(x.debit_share_value_ma12) else float(x.debit_share_value_ma12),
                  float(x.avg_ticket_debit), float(x.avg_ticket_credit)], col=11, fmt={12: PCT1, 13: PCT1, 14: "0.00", 15: "0.00"})
    rs += 1
sept_first, sept_last = 6, rs - 1
rs += 1
wsd.cell(rs, 11, "8. Last 60 months (full history in data/processed/card_mix_monthly.csv)").font = H2; rs += 1
header(wsd, rs, ["Month", "Debit A$m", "Credit A$m", "Debit share", "12m avg", "YoY change", "Foreign share"], col=11); rs += 1
for _, x in cm.sort_values("period_end").tail(60).iterrows():
    put(wsd, rs, [x.period_end.date(), float(x.debit_purchases_value_m), float(x.credit_purchases_value_m), float(x.debit_share_value),
                  float(x.debit_share_value_ma12), None if pd.isna(x.debit_share_value_yoy) else float(x.debit_share_value_yoy),
                  None if pd.isna(x.foreign_share_acquired_value) else float(x.foreign_share_acquired_value)],
        col=11, fmt={11: "yyyy-mm", 12: "#,##0", 13: "#,##0", 14: PCT1, 15: PCT1, 16: '+0.00%;-0.00%', 17: PCT2})
    rs += 1
ch = LineChart()
ch.title = "Debit share of card purchase value (September)"
ch.y_axis.number_format = "0%"
ch.y_axis.title = "Debit share"
ch.height, ch.width = 8, 16
ch.add_data(Reference(wsd, min_col=12, min_row=5, max_row=sept_last), titles_from_data=True)
ch.set_categories(Reference(wsd, min_col=11, min_row=6, max_row=sept_last))
ch.legend = None
wsd.add_chart(ch, "R5")
bc = BarChart(); bc.type = "bar"
bc.title = "Small-merchant MSF by large acquirer (C10, Sep-26 qtr)"
bc.x_axis.number_format = "0.0%"
bc.height, bc.width = 9, 16
bc.add_data(Reference(wsd, min_col=3, min_row=c10_first - 1, max_row=c10_last), titles_from_data=True)
bc.set_categories(Reference(wsd, min_col=1, min_row=c10_first, max_row=c10_last))
bc.legend = None
wsd.add_chart(bc, "R24")

# ===================================================================== Inputs
ws = wb.create_sheet("Inputs")
title(ws, "Inputs: every model parameter", "Yellow = editable assumption. Blue = RBA fact or derived from RBA statistics (linked to RBA_data). Named ranges in column J are used by Model, Scenarios and Sensitivity.")
widths(ws, {"A": 6, "B": 44, "C": 13, "D": 13, "E": 13, "F": 9, "G": 13, "H": 18, "I": 70, "J": 22})
header(ws, 4, ["ID", "Parameter", "Base", "Low", "High", "Unit", "Evidence", "Source ID", "Note", "Named range"])
order = ["P01", "P02", "P03", "P04", "P05", "P06", "P07", "P08", "P09", "P10", "P11", "P12", "P13", "P14", "P15", "P16"]
nr = {"P01": "in_turnover", "P02": "in_card_share", "P03": "in_avg_ticket", "P04": "in_mix_debit", "P05": "in_mix_credit",
      "P06": "in_mix_foreign", "P07": "in_surcharge", "P08": "in_msf_before", "P09": "in_if_credit_before", "P10": "in_cap_credit",
      "P11": "in_if_debit_before", "P12": "in_cap_debit", "P13": "in_if_foreign_before", "P14": "in_cap_foreign",
      "P15": "in_pass_through", "P16": "in_msf_median_small"}
row_of = {}
for i, pid in enumerate(order):
    rrow = 5 + i
    row_of[pid] = rrow
    x = inputs.loc[pid]
    basev, low, high = x["base"], x["low"], x["high"]
    # link derived values to RBA_data so the lineage is visible
    links = {
        "P05": "=RBA_data!B7", "P06": "=RBA_data!B8", "P04": "=1-C9-C10",
        "P09": f"=RBA_data!B{ifrow[('Domestic','Credit')]}", "P11": f"=RBA_data!B{ifrow[('Domestic','Debit & prepaid')]}",
        "P13": f"=RBA_data!B{intl_row}", "P16": f"=RBA_data!B{c10_rows['small_median']}",
    }
    bcell = links.get(pid, float(basev))
    unit = "A$" if pid in ("P01", "P03") else "%"
    vals = [pid, x["parameter"], bcell,
            None if pd.isna(low) else (f"=RBA_data!B{c10_rows['small_min']}" if pid == "P16" else float(low)),
            None if pd.isna(high) else (f"=RBA_data!B{c10_rows['small_max']}" if pid in ("P16",) else float(high)),
            unit, x["evidence"], x["source_id"], x["note"], nr[pid]]
    put(ws, rrow, vals, wrap=True)
    fill = INPUT_FILL if x["evidence"] == "ASSUMPTION" else FACT_FILL
    for col in (3, 4, 5):
        c = ws.cell(rrow, col)
        c.fill = fill
        c.number_format = "#,##0" if pid == "P01" else ("0.00" if pid == "P03" else ("0.0%" if pid in ("P02", "P04", "P05", "P06", "P15") else "0.000%"))
    ws.row_dimensions[rrow].height = 42
    name(wb, nr[pid], f"Inputs!$C${rrow}")
# scenario grid values
ws["A23"] = "Scenario grid values (27 core scenarios = 3 turnover x 3 card share x 3 pass-through; brief s3.3)"; ws["A23"].font = H2
header(ws, 24, ["Level", "Turnover (A$)", "Card share", "Pass-through", "Turnover label", "Card label", "Pass label"], col=1)
for lvl, (t, c, p) in enumerate([(250000, 0.80, 0.0), (500000, 0.90, 0.5), (1000000, 0.95, 1.0)], start=1):
    rr = 24 + lvl
    put(ws, rr, [lvl, t, c, p, f'="A$"&TEXT(B{rr}/1000,"#,##0")&"k"', f'=TEXT(C{rr},"0%")&" card"', f'=TEXT(D{rr},"0%")&" passed on"'])
    for col in (2, 3, 4):
        ws.cell(rr, col).fill = INPUT_FILL
    ws.cell(rr, 2).number_format = "#,##0"
    ws.cell(rr, 3).number_format = "0%"
    ws.cell(rr, 4).number_format = "0%"
name(wb, "sc_turnover", "Inputs!$B$25:$B$27")
name(wb, "sc_card", "Inputs!$C$25:$C$27")
name(wb, "sc_pass", "Inputs!$D$25:$D$27")
name(wb, "sc_card_labels", "Inputs!$F$25:$F$27")
ws.freeze_panes = "C5"

# ===================================================================== Lookup
ws = wb.create_sheet("Lookup")
title(ws, "Lookup: scenario key -> parameter set", "Model and Scenarios read these rows with XLOOKUP. Keys: T = turnover level, C = card share level, P = pass-through level (levels on Inputs rows 25-27).")
widths(ws, {"A": 12, "B": 52, "C": 14, "D": 12, "E": 13, "F": 7, "G": 7, "H": 7})
header(ws, 4, ["Key", "Description", "Turnover", "Card share", "Pass-through", "T", "C", "P"])
put(ws, 5, ["BASE", "Base case (Inputs)", "=in_turnover", "=in_card_share", "=in_pass_through", "", "", ""], fill=SUB_FILL)
rr = 6
for t in (1, 2, 3):
    for c in (1, 2, 3):
        for p in (1, 2, 3):
            put(ws, rr, [f"T{t}-C{c}-P{p}",
                         f'=TEXT(C{rr},"A$#,##0")&" turnover, "&TEXT(D{rr},"0%")&" card, "&TEXT(E{rr},"0%")&" pass-through"',
                         f"=INDEX(sc_turnover,F{rr})", f"=INDEX(sc_card,G{rr})", f"=INDEX(sc_pass,H{rr})", t, c, p])
            rr += 1
for r_ in range(5, rr):
    ws.cell(r_, 3).number_format = "#,##0"
    ws.cell(r_, 4).number_format = "0%"
    ws.cell(r_, 5).number_format = "0%"
LOOK_LAST = rr - 1
ws.freeze_panes = "A5"

# ====================================================================== Model
ws = wb.create_sheet("Model")
title(ws, "Model: annual card cost for one café, before vs after the reform",
      "Annualised steady state with all caps in force (domestic caps 1 Oct 2026, foreign-card cap 1 Apr 2027). Change B4 to run any scenario.")
widths(ws, {"A": 46, "B": 17, "C": 17, "D": 17, "E": 13, "F": 15, "G": 14, "H": 50})
ws["A4"] = "Scenario (dropdown)"; ws["A4"].font = BOLD
ws["B4"] = "BASE"; ws["B4"].fill = INPUT_FILL; ws["B4"].font = BOLD; ws["B4"].border = BOX
ws["C4"] = f"=_xlfn.XLOOKUP(B4,Lookup!$A$5:$A${LOOK_LAST},Lookup!$B$5:$B${LOOK_LAST})"
dv = DataValidation(type="list", formula1=f"=Lookup!$A$5:$A${LOOK_LAST}", allow_blank=False)
ws.add_data_validation(dv); dv.add("B4")
X = lambda col: f"=_xlfn.XLOOKUP($B$4,Lookup!$A$5:$A${LOOK_LAST},Lookup!${col}$5:${col}${LOOK_LAST})"
ws["A6"] = "1. Café profile"; ws["A6"].font = H2
prof = [
    (7, "Annual turnover", X("C"), "#,##0", "Scenario value (Lookup)"),
    (8, "Card share of sales", X("D"), "0%", "Scenario value (Lookup)"),
    (9, "Pass-through of interchange saving", X("E"), "0%", "Scenario value (Lookup)"),
    (10, "Average ticket (A$)", "=in_avg_ticket", "0.00", "Inputs P03"),
    (11, "Surcharge charged before 1 Oct 2026", "=in_surcharge", "0.0%", "Inputs P07"),
    (12, "Card sales (A$ a year)", "=B7*B8", "#,##0", "Turnover x card share"),
    (13, "Card orders a year", "=B12/B10", "#,##0", "Card sales / average ticket"),
]
for r_, lab, f, fmt, note in prof:
    put(ws, r_, [lab, f], fmt={2: fmt})
    ws.cell(r_, 8, note).font = NOTE
ws["A15"] = "2. Wholesale cost change: interchange per A$ of card sales"; ws["A15"].font = H2
header(ws, 16, ["Card type", "Share of card value", "IF before", "New cap", "Saving (pp)", "Weighted saving", "Cap applies from", "Source"])
mix_rows = [
    (17, "Domestic debit & prepaid", "=in_mix_debit", "=in_if_debit_before", "=in_cap_debit", "1 Oct 2026", "Mix: C1.1/C2.1; IF: C12; cap: S01 Ch.3"),
    (18, "Domestic consumer credit", "=in_mix_credit", "=in_if_credit_before", "=in_cap_credit", "1 Oct 2026", "Mix: C1.1; IF: C12; cap: S01 Ch.3"),
    (19, "Foreign-issued cards", "=in_mix_foreign", "=in_if_foreign_before", "=in_cap_foreign", "1 Apr 2027", "Mix: C1.1/C2.1; IF: C12; cap: S01 Ch.3"),
]
for r_, lab, m, b, c, d, s in mix_rows:
    put(ws, r_, [lab, m, b, c, f"=MAX(0,C{r_}-D{r_})", f"=B{r_}*E{r_}", d, s], fmt={2: PCT1, 3: PCT3, 4: PCT3, 5: PCT3, 6: PCT3})
put(ws, 20, ["Total", "=SUM(B17:B19)", "", "", "", "=SUM(F17:F19)", "", "Weighted saving rate before pass-through"], font=BOLD, fmt={2: PCT1, 6: PCT3})
ws["F20"].fill = KPI_FILL
name(wb, "m_saving_rate", "Model!$F$20")
ws["A22"] = "3. Before vs after (A$ a year)"; ws["A22"].font = H2
header(ws, 23, ["Item", "Before (to 30 Sep 2026)", "After (all caps in force)", "Change", "", "", "", "How it is calculated"])
ba = [
    (24, "MSF rate (single-rate plan)", "=in_msf_before", "=B24-B9*F20", "=C24-B24", PCT3, "After = before - pass-through x weighted saving"),
    (25, "MSF paid", "=B12*B24", "=B12*C24", "=C25-B25", AUD0, "Card sales x MSF rate"),
    (26, "Surcharge collected from customers", "=B12*B11", 0, "=C26-B26", AUD0, "Surcharges on designated cards end 1 Oct 2026"),
    (27, "Net card cost (MSF - surcharge)", "=B25-B26", "=C25-C26", "=C27-B27", AUD0, "What card acceptance really costs the café"),
    (28, "Net card cost as % of turnover", "=B27/B7", "=C27/B7", "=C28-B28", PCT2, ""),
]
for r_, lab, b, c, d, fmt, note in ba:
    put(ws, r_, [lab, b, c, d], fmt={2: fmt, 3: fmt, 4: fmt})
    ws.cell(r_, 8, note).font = NOTE
ws["A30"] = "4. Key results"; ws["A30"].font = H2
kp = [
    (31, "Net annual change in card cost (+ = cost rises)", "=D27", AUD0, "Q1"),
    (32, "Per month", "=B31/12", AUD0, ""),
    (33, "Per card order", "=B31/B13", AUD2, "Uses average ticket"),
    (34, "Price rise on all sales to keep profit unchanged", "=B31/(B7*(1-B8*C24))", PCT2, "Q3: extra card revenue also pays MSF; negative = room to cut prices"),
    (35, "Interchange saving passed to the café (A$ a year)", "=B12*B9*F20", AUD0, ""),
    (36, "Surcharge revenue lost (A$ a year)", "=B26", AUD0, ""),
]
for r_, lab, f, fmt, note in kp:
    put(ws, r_, [lab, f], fmt={2: fmt}, fill=None)
    ws.cell(r_, 2).fill = KPI_FILL
    ws.cell(r_, 2).font = BOLD
    ws.cell(r_, 8, note).font = NOTE
name(wb, "m_net_change", "Model!$B$31")
ws["A38"] = "5. Plan review: the café's plan choice vs the reform"; ws["A38"].font = H2
pr = [
    (39, "Current MSF (single-rate plan, excl. GST)", "=in_msf_before", PCT2, "Assumption: 1.4% excluding GST, same basis as C10 (S01 Ch.6 about 1.4% cost of acceptance)"),
    (40, "Median small-merchant MSF, 12 large acquirers", "=in_msf_median_small", PCT2, "C10 CMSFSTOT, Sep-2026 qtr (Inputs P16)"),
    (41, "Annual saving from moving to a median-priced plan", "=B12*MAX(0,B39-B40)", AUD0, ""),
    (42, "Reform saving at 100% pass-through", "=B12*F20", AUD0, ""),
    (43, "Plan review saving / reform saving", "=IF(B42=0,0,B41/B42)", '0.0"x"', "How many times bigger the plan decision is"),
]
for r_, lab, f, fmt, note in pr:
    put(ws, r_, [lab, f], fmt={2: fmt})
    ws.cell(r_, 8, note).font = NOTE
ws["B41"].fill = KPI_FILL; ws["B43"].fill = KPI_FILL
ws.freeze_panes = "A5"

# ================================================================== Scenarios
ws = wb.create_sheet("Scenarios")
title(ws, "Scenarios: 27 core cases (3 turnover x 3 card share x 3 pass-through)",
      "Prior surcharge, card mix and interchange rates stay at base (Inputs). 0%/1.5% surcharge versions are in data/processed/scenarios_81.csv for the dashboards.")
cols = ["No", "Key", "Turnover", "Card", "Pass-through", "Turnover A$", "Card share", "Pass-through %", "Card sales",
        "MSF before A$", "Surcharge before A$", "Net cost before A$", "MSF rate after", "Net cost after A$", "Net annual change A$",
        "% of turnover", "Price rise needed", "Per card order A$"]
header(ws, 4, cols)
widths(ws, {get_column_letter(i): w for i, w in enumerate([5, 10, 10, 10, 14, 12, 9, 11, 12, 12, 12, 12, 11, 12, 13, 10, 11, 11], start=1)})
LK = f"Lookup!$A$5:$A${LOOK_LAST}"
i = 0
for t in (1, 2, 3):
    for c in (1, 2, 3):
        for p in (1, 2, 3):
            r_ = 5 + i
            key = f"T{t}-C{c}-P{p}"
            row = [i + 1, key,
                   f'="A$"&TEXT(F{r_}/1000,"#,##0")&"k"', f'=TEXT(G{r_},"0%")&" card"', f'=TEXT(H{r_},"0%")&" passed on"',
                   f"=_xlfn.XLOOKUP($B{r_},{LK},Lookup!$C$5:$C${LOOK_LAST})",
                   f"=_xlfn.XLOOKUP($B{r_},{LK},Lookup!$D$5:$D${LOOK_LAST})",
                   f"=_xlfn.XLOOKUP($B{r_},{LK},Lookup!$E$5:$E${LOOK_LAST})",
                   f"=F{r_}*G{r_}", f"=I{r_}*in_msf_before", f"=I{r_}*in_surcharge", f"=J{r_}-K{r_}",
                   f"=in_msf_before-H{r_}*m_saving_rate", f"=I{r_}*M{r_}", f"=N{r_}-L{r_}", f"=O{r_}/F{r_}",
                   f"=O{r_}/(F{r_}*(1-G{r_}*M{r_}))", f"=O{r_}/(I{r_}/in_avg_ticket)"]
            put(ws, r_, row, fmt={6: "#,##0", 7: "0%", 8: "0%", 9: "#,##0", 10: "#,##0", 11: "#,##0", 12: "#,##0",
                                  13: PCT3, 14: "#,##0", 15: AUD0, 16: PCT2, 17: PCT2, 18: AUD2})
            ws.cell(r_, 15).fill = KPI_FILL
            ws.cell(r_, 17).fill = KPI_FILL
            i += 1
SC_LAST = 4 + i
# SUMIFS heatmap (pivot-style)
ws["T2"] = "Heatmap: net annual change (A$) by turnover x pass-through"; ws["T2"].font = H2
ws["T3"] = "Card share filter:"; ws["T3"].font = BOLD
ws["U3"] = "=Inputs!F26"; ws["U3"].fill = INPUT_FILL; ws["U3"].border = BOX
dv2 = DataValidation(type="list", formula1="=Inputs!$F$25:$F$27"); ws.add_data_validation(dv2); dv2.add("U3")
header(ws, 5, ["Turnover \\ Pass-through", "=Inputs!G25", "=Inputs!G26", "=Inputs!G27"], col=20)
for k in range(3):
    r_ = 6 + k
    ws.cell(r_, 20, f"=Inputs!E{25+k}").font = BOLD
    for j in range(3):
        col = 21 + j
        cl = get_column_letter(col)
        ws.cell(r_, col, f"=SUMIFS($O$5:$O${SC_LAST},$C$5:$C${SC_LAST},$T{r_},$E$5:$E${SC_LAST},{cl}$5,$D$5:$D${SC_LAST},$U$3)").number_format = AUD0
        ws.cell(r_, col).border = BOX
ws.conditional_formatting.add("U6:W8", ColorScaleRule(start_type="min", start_color="E7F5EF", mid_type="percentile", mid_value=50, mid_color="FFF4CC", end_type="max", end_color="F4B183"))
ws["T10"] = "Price rise needed, same layout"; ws["T10"].font = BOLD
header(ws, 11, ["Turnover \\ Pass-through", "=Inputs!G25", "=Inputs!G26", "=Inputs!G27"], col=20)
for k in range(3):
    r_ = 12 + k
    ws.cell(r_, 20, f"=Inputs!E{25+k}").font = BOLD
    for j in range(3):
        col = 21 + j
        cl = get_column_letter(col)
        ws.cell(r_, col, f"=SUMIFS($Q$5:$Q${SC_LAST},$C$5:$C${SC_LAST},$T{r_},$E$5:$E${SC_LAST},{cl}$11,$D$5:$D${SC_LAST},$U$3)").number_format = PCT2
        ws.cell(r_, col).border = BOX
ws.conditional_formatting.add("U12:W14", ColorScaleRule(start_type="min", start_color="E7F5EF", end_type="max", end_color="F4B183"))
widths(ws, {"S": 3, "T": 22, "U": 15, "V": 15, "W": 15})
ws["T16"] = "Google Sheets version: a native pivot table of the same data is at T18."; ws["T16"].font = NOTE
ws.freeze_panes = "C5"

# ================================================================ Sensitivity
ws = wb.create_sheet("Sensitivity")
title(ws, "Sensitivity: one parameter at a time, low to high", "Every other parameter stays at its base value (Inputs). Base café = BASE scenario.")
params = ["P01", "P02", "P15", "P07", "P05", "P06", "P09", "P11", "P13", "P08", "P03"]
calc_cols = ["ID", "Parameter", "Case", "Value", "Turnover", "Card share", "Pass-through", "Surcharge", "Mix credit", "Mix foreign",
             "IF credit", "IF debit", "IF foreign", "MSF before", "Ticket", "Card sales", "Saving rate", "MSF after", "Net change A$", "Price rise"]
header(ws, 4, calc_cols)
widths(ws, {get_column_letter(i): w for i, w in enumerate([6, 40, 7, 11, 11, 9, 9, 9, 9, 9, 9, 9, 9, 9, 8, 11, 10, 10, 12, 10], start=1)})
pmap = {"P01": 5, "P02": 6, "P15": 7, "P07": 8, "P05": 9, "P06": 10, "P09": 11, "P11": 12, "P13": 13, "P08": 14, "P03": 15}
basename = {5: "in_turnover", 6: "in_card_share", 7: "in_pass_through", 8: "in_surcharge", 9: "in_mix_credit", 10: "in_mix_foreign",
            11: "in_if_credit_before", 12: "in_if_debit_before", 13: "in_if_foreign_before", 14: "in_msf_before", 15: "in_avg_ticket"}
INP = "Inputs!$A$5:$A$20"


def calc_row(r_, pid, case):
    ws.cell(r_, 1, pid)
    ws.cell(r_, 2, f"=_xlfn.XLOOKUP(A{r_},{INP},Inputs!$B$5:$B$20)" if pid != "BASE" else "Base case")
    ws.cell(r_, 3, case)
    if pid == "BASE":
        ws.cell(r_, 4, "")
    else:
        colsrc = "D" if case == "Low" else "E"
        ws.cell(r_, 4, f"=_xlfn.XLOOKUP(A{r_},{INP},Inputs!${colsrc}$5:${colsrc}$20)")
    for col in range(5, 16):
        ws.cell(r_, col, f'=IF($A{r_}="{[k for k, v in pmap.items() if v == col][0]}",$D{r_},{basename[col]})')
    ws.cell(r_, 16, f"=E{r_}*F{r_}")
    ws.cell(r_, 17, f"=I{r_}*MAX(0,K{r_}-in_cap_credit)+(1-I{r_}-J{r_})*MAX(0,L{r_}-in_cap_debit)+J{r_}*MAX(0,M{r_}-in_cap_foreign)")
    ws.cell(r_, 18, f"=N{r_}-G{r_}*Q{r_}")
    ws.cell(r_, 19, f"=P{r_}*R{r_}-(P{r_}*N{r_}-P{r_}*H{r_})")
    ws.cell(r_, 20, f"=S{r_}/(E{r_}*(1-F{r_}*R{r_}))")
    for col, fmt in {4: "General", 5: "#,##0", 6: "0%", 7: "0%", 8: "0.0%", 9: PCT1, 10: PCT1, 11: PCT3, 12: PCT3, 13: PCT3,
                     14: PCT2, 15: "0.00", 16: "#,##0", 17: PCT3, 18: PCT3, 19: AUD0, 20: PCT2}.items():
        ws.cell(r_, col).number_format = fmt
        ws.cell(r_, col).border = BOX


calc_row(5, "BASE", "Base")
rr = 6
for pid in params:
    for case in ("Low", "High"):
        calc_row(rr, pid, case)
        rr += 1
# summary block (tornado data), rows 26-37, ordered by base-case swing from the SQL engine
ws["A30"] = "Tornado data (rows ordered by base-case swing; Rank updates live)"; ws["A30"].font = H2
header(ws, 31, ["ID", "Parameter", "Low value", "High value", "Net change at low", "Net change at high", "Low - base", "High - base", "Swing", "Rank"])
sens_order = list(sens.input_id)
for k, pid in enumerate(sens_order):
    r_ = 32 + k
    lo = 6 + params.index(pid) * 2
    hi = lo + 1
    vals = [pid, f"=B{lo}", f"=D{lo}", f"=D{hi}", f"=S{lo}", f"=S{hi}", f"=E{r_}-$S$5", f"=F{r_}-$S$5", f"=ABS(F{r_}-E{r_})",
            f"=RANK(I{r_},$I$32:$I${32+len(sens_order)-1},0)"]
    put(ws, r_, vals, fmt={5: AUD0, 6: AUD0, 7: AUD0, 8: AUD0, 9: AUD0})
    fmt_v = "#,##0" if pid == "P01" else ("0.00" if pid == "P03" else "0.0%" if pid in ("P02", "P15", "P05", "P06") else PCT3)
    ws.cell(r_, 3).number_format = fmt_v
    ws.cell(r_, 4).number_format = fmt_v
ws["A44"] = "Base-case net annual change:"; ws["A44"].font = BOLD
ws["E44"] = "=S5"; ws["E44"].number_format = AUD0; ws["E44"].fill = KPI_FILL
last = 32 + len(sens_order) - 1
tc = BarChart(); tc.type = "bar"; tc.grouping = "stacked"; tc.overlap = 100
tc.title = "Tornado: change in net annual card cost vs base (A$)"
tc.height, tc.width = 10, 20
tc.add_data(Reference(ws, min_col=7, min_row=31, max_row=last), titles_from_data=True)
tc.add_data(Reference(ws, min_col=8, min_row=31, max_row=last), titles_from_data=True)
tc.set_categories(Reference(ws, min_col=2, min_row=32, max_row=last))
tc.y_axis.number_format = '"A$"#,##0'
tc.x_axis.scaling.orientation = "maxMin"
wsd_anchor = "L30"
ws.add_chart(tc, wsd_anchor)
ws.freeze_panes = "C5"

# ======================================================================= Memo
ws = wb.create_sheet("Memo")
title(ws, "Memo: how an SME payments provider should respond to the card surcharge ban")
widths(ws, {"A": 120})
memo_lines = open(ROOT / "docs" / "memo.md", encoding="utf-8").read().splitlines() if (ROOT / "docs" / "memo.md").exists() else ["(memo is written in docs/memo.md)"]
r_ = 3
for line in memo_lines:
    if line.startswith("# "):
        continue
    c = ws.cell(r_, 1, line.replace("**", "").lstrip("#").strip() if line.strip() else "")
    c.alignment = WRAP
    if line.startswith("## ") or line.startswith("### "):
        c.font = H2
    r_ += 1

# =============================================================== User_Stories
ws = wb.create_sheet("User_Stories")
title(ws, "User stories: merchant card-cost calculator for sales and onboarding", "Product concept from memo recommendation 1. Priority uses MoSCoW.")
widths(ws, {"A": 7, "B": 18, "C": 60, "D": 70, "E": 9, "F": 10})
header(ws, 4, ["ID", "Persona", "User story", "Acceptance criteria (Given / When / Then)", "Priority", "Links to"])
stories = [
    ["US-01", "Sales rep", "As a sales rep, I want to enter a café's turnover, card share and current surcharge and see its annual card-cost change, so that I can explain the new pricing in one conversation.",
     "Given turnover, card share and prior surcharge are entered, when I press Calculate, then the tool shows net annual change, change per order and the price rise needed, matching the Model sheet to the dollar; and missing inputs show a clear error.", "Must", "REQ-01, REQ-04"],
    ["US-02", "Sales rep", "As a sales rep, I want to compare a prospect's current MSF with the published median for small merchants, so that I can show whether they are overpaying.",
     "Given the merchant's current MSF, when the comparison loads, then it shows the latest RBA C10 median, min and max with the quarter label, and the A$ a year difference at their card sales.", "Must", "REQ-05"],
    ["US-03", "Café owner", "As a café owner who used to surcharge, I want to see how much to raise menu prices to keep my margin, so that I can reprice once instead of guessing.",
     "Given my prior surcharge and average ticket, when I view the result, then I see the % price rise and the cents per average order, with a note that discounts for other payment methods are still allowed.", "Should", "REQ-04"],
    ["US-04", "Partnerships manager", "As a partnerships manager, I want a list of merchant segments ranked by expected cost change, so that I can prioritise partner campaigns (e.g. hospitality associations).",
     "Given the 81 scenario rows, when I filter by surcharge level and card share, then segments are ranked by A$ change and the export is a CSV that opens in Excel.", "Should", "REQ-08"],
    ["US-05", "Onboarding specialist", "As an onboarding specialist, I want the new merchant statement fields (domestic vs foreign, card-present vs online, interchange passed on) explained on one screen, so that new merchants understand their first statement after 1 Apr 2027.",
     "Given a sample statement, when I open the explainer, then each new field required by the RBA has a one-line plain-English definition and an example value, and the screen passes a readability check (grade 8 or lower).", "Could", "REQ-09"],
]
for k, s in enumerate(stories):
    put(ws, 5 + k, s, wrap=True)
    ws.row_dimensions[5 + k].height = 90

# ============================================================== Process_Flows
ws = wb.create_sheet("Process_Flows")
title(ws, "Merchant payment flow: as-is vs to-be", "Diagrams are in docs/process_flows.md (Mermaid) and on the project page. * = step that changes after the reform.")
widths(ws, {"A": 6, "B": 22, "C": 46, "D": 46, "E": 40})
header(ws, 4, ["Step", "Actor", "As-is (to 30 Sep 2026)", "To-be (from 1 Oct 2026 / 1 Apr 2027)", "Sales / onboarding touchpoint"])
flow = [
    ["1", "Customer", "Sees menu price; may face a 1-1.5% card surcharge at the till", "* Sees one all-in price; no surcharge on eftpos, Mastercard, Visa", ""],
    ["2", "Café POS / terminal", "Adds surcharge (often same rate for all cards)", "* Surcharge function switched off; optional discount for preferred methods", "Onboarding: terminal settings check"],
    ["3", "Acquirer / PSP", "Charges MSF; single-rate plan blends debit, credit, foreign", "* Interchange caps lower (domestic 1 Oct 2026, foreign 1 Apr 2027); MSF should fall if passed on", "Sales: proactive repricing call"],
    ["4", "Monthly statement", "Total fees, limited breakdown", "* Breakdown domestic vs foreign and CP vs CNP (from 1 Apr 2027)", "Onboarding: statement explainer (US-05)"],
    ["5", "Public data", "No acquirer-level fee data", "* Large acquirers publish small-merchant MSF from 30 Oct 2026 and the RBA republishes it in table C10; pass-through from 30 Jan 2027", "Sales: benchmark comparison (US-02)"],
    ["6", "Café owner query", "Calls provider about fees or surcharge rules", "* Calls about price changes and whether savings were passed on", "Sales: cost calculator (US-01, US-03)"],
]
for k, f in enumerate(flow):
    put(ws, 5 + k, f, wrap=True)
    ws.row_dimensions[5 + k].height = 45

# ============================================================== Decision_Log
ws = wb.create_sheet("Decision_Log")
title(ws, "Decision log", "Three lines per decision: what, why, evidence. Times are Sydney time.")
widths(ws, {"A": 12, "B": 52, "C": 58, "D": 40})
header(ws, 4, ["Date", "Decision", "Why", "Evidence"])
log = [
    [SNAPSHOT, "Use RBA statistical tables C1.1, C2.1, C3, C10, C12 frozen as a snapshot", "Reproducible numbers; tables published monthly/quarterly may be revised", "raw_ sheets; data/raw"],
    [SNAPSHOT, "Card mix from value acquired in Australia (12 months to Sep 2026): 59.7% debit, 37.1% credit, 3.2% foreign", "Acquirer-side data includes foreign-issued cards, which a café accepts; replaces the brief's placeholder 60:35:5", "SQL 02; Figure F10"],
    [SNAPSHOT, "'Before' interchange = Sep-2026 quarter network averages (C12), high case = old caps", "Sourced and conservative; RBA says small merchants pay near caps, so the high case brackets the likely result", "SQL 03; Inputs P09, P11, P13"],
    [SNAPSHOT, "Base café = A$500k, 90% card, single-rate 1.4% MSF, 1% prior surcharge, 50% pass-through", "Mid values of the brief's grid; 81% of small merchants are on single-rate or blended plans", "S00 s3.3; S01 Ch.6"],
    [SNAPSHOT, "Report results as an annual steady state with all caps in force", "Simpler to explain; the foreign-card cap starts 6 months after the domestic caps", "S03 Table 10"],
    [SNAPSHOT, "Cross-check bottom-up savings against the RBA's A$910m", "Tests whether the rates and caps are applied correctly", "RBA_data block 4: A$1.07bn upper bound (+18%)"],
    [SNAPSHOT, "Verify Excel results against the SQL scenario engine", "Two independent implementations of the same formulas catch formula errors", "python/verify_workbook.py: 27/27 scenarios match to < A$0.01"],
    [SNAPSHOT, "Fee basis: all amounts exclude GST; the café's 1.4% plan is an MSF excluding GST, compared like for like with C10", "RBA MSF data are net of rebates and GST and exclude terminal hire; public provider list prices usually include GST", "RBA merchant service fee data page; independent check 1 Dec 2026"],
    [SNAPSHOT, "Keep the A$1,688 headline and add a sensitivity: if the café's 1.4% includes GST, the plan-review saving is about A$1,115 (2.5 times A$442)", "The recommendation holds either way; one fee basis keeps the model, dashboards and memo consistent", "A$450,000 x (1.4%/1.1 - 1.025%)"],
    [SNAPSHOT, "Date the fee transparency as acquirer disclosures from 30 Oct 2026 that the RBA republishes in table C10; give no RBA release date", "The RBA pages checked on 1 Dec 2026 do not state when C10 was first released", "RBA merchant service fee data page; Payments System Board media release, 19 Nov 2026"],
    [SNAPSHOT, "Leave out the fee on the surcharge itself (about A$63 a year; base case would be A$4,216) and say so in the limitations", "Small next to the A$4,500 lost surcharge", "Memo limitations"],
]
for k, l in enumerate(log):
    put(ws, 5 + k, l, wrap=True)
    ws.row_dimensions[5 + k].height = 40

# ================================================================= raw_ sheets
raw_map = [("raw_C1.1_credit", "c1.1-aggregate.csv"), ("raw_C2.1_debit", "c2.1-aggregate.csv"), ("raw_C3_merchant_fees", "c3-data.csv"),
           ("raw_C10_acquirer_MSF", "c10-data.csv"), ("raw_C12_IF_Visa", "c12-interchange-fees-visa.csv"),
           ("raw_C12_IF_Mastercard", "c12-interchange-fees-mastercard.csv"), ("raw_C12_IF_eftpos", "c12-interchange-fees-eftpos.csv")]
for sheet, fn in raw_map:
    ws = wb.create_sheet(sheet)
    with open(RAW / fn, newline="", encoding="utf-8") as f:
        for i, row in enumerate(csv.reader(f), start=1):
            out = []
            for v in row:
                if v == "":
                    out.append(None)
                    continue
                try:
                    if len(v) == 10 and v[4] == "-" and v[7] == "-":
                        out.append(dt.datetime.strptime(v, "%Y-%m-%d").date())
                        continue
                except ValueError:
                    pass
                try:
                    out.append(float(v))
                except ValueError:
                    out.append(v)
            ws.append(out)
    for row in ws.iter_rows(min_col=1, max_col=1):
        for c in row:
            if isinstance(c.value, dt.date):
                c.number_format = "yyyy-mm-dd"
    ws.freeze_panes = "B10"
    ws.column_dimensions["A"].width = 14

# tab colours
for nm, colr in [("README", NAVY), ("Requirements", TEAL), ("Data_Dictionary", TEAL), ("Sources", TEAL), ("Figure_Register", TEAL),
                 ("Inputs", "D4A017"), ("Model", "2E7D32"), ("Lookup", "2E7D32"), ("Scenarios", "2E7D32"), ("Sensitivity", "2E7D32"),
                 ("RBA_data", "1565C0"), ("Memo", "6A1B9A"), ("User_Stories", "6A1B9A"), ("Process_Flows", "6A1B9A"), ("Decision_Log", "6A1B9A")]:
    wb[nm].sheet_properties.tabColor = colr

OUT.parent.mkdir(parents=True, exist_ok=True)
wb.save(OUT)
print("saved", OUT)
