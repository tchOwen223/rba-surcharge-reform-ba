# RBA card surcharge reform: a self-directed business analyst practice project

A self-directed business analyst practice project by **Owen Tsai** (Macquarie University). No company commissioned it; I set the question and did the work to practise the full business analysis cycle on public data. From 1 October 2026 the Reserve Bank of Australia removed card surcharges on eftpos, Mastercard and Visa and lowered interchange caps. The project takes one business question through the full analysis cycle: how should an SME payments provider's sales and partnership teams respond? The worked example is an illustrative small merchant, modelled on a Sydney café.

> **Data notice.** Everything here uses public data: the RBA's *Review of Merchant Card Payment Costs and Surcharging: Conclusions Paper* (March 2026) and RBA statistical tables C1.1, C2.1, C3, C10 and C12, frozen as a snapshot on 1 December 2026. No KPay data, and no data from any payments provider, is used. Not affiliated with KPay or the RBA.

## The answer

Small merchants that used to add a 1% card surcharge now pay more for card acceptance in all 27 scenarios tested. The illustrative merchant (A$500k turnover, 90% card, 1.4% single-rate plan, half of the interchange saving passed on) pays about **A$4,300 a year more**, because the surcharge revenue it lost is about ten times the full interchange saving it can gain. Keeping profit unchanged needs a **0.87% price rise**, about 17 cents on a A$20 order. Moving the same merchant to a median-priced plan saves **A$1,688 a year**, 3.8 times the reform saving, which makes a plan and pricing review the strongest sales opening. All amounts exclude GST, the same basis as RBA table C10; if the merchant's 1.4% includes GST, the plan-review saving is about A$1,115 (2.5 times).

## Business analysis skills shown

| Skill | Where |
|---|---|
| Problem framing, scope and assumptions | [docs/requirements.md](docs/requirements.md) (sections A, C, E, F) |
| Stakeholder analysis (influence, interest, decision needed) | [docs/requirements.md](docs/requirements.md) (section B) |
| Requirements with acceptance criteria; user stories (Given/When/Then) | [docs/requirements.md](docs/requirements.md) (section D), [docs/user_stories.md](docs/user_stories.md) |
| As-is and to-be process modelling | [docs/process_flows.md](docs/process_flows.md) |
| Regulatory analysis and data sourcing | [docs/figure_register.md](docs/figure_register.md), [docs/sources.md](docs/sources.md), `data/raw/` |
| Data modelling and SQL | `sql/`, [docs/data_dictionary.md](docs/data_dictionary.md) |
| Financial modelling, scenario and sensitivity analysis | `model/`, `sql/05_scenarios.sql`, `sql/06_sensitivity.sql` |
| Dashboards and BI (Tableau, Power BI) | `dashboards/` |
| Verification and quality control | `python/verify_workbook.py`, [docs/decision_log.md](docs/decision_log.md) |
| Recommendation and stakeholder communication | [docs/memo.md](docs/memo.md), [docs/pdf/memo.pdf](docs/pdf/memo.pdf) |

What each one shows: [docs/case_study.md](docs/case_study.md). Business analysis pack (PDF): [docs/pdf/ba_pack.pdf](docs/pdf/ba_pack.pdf).

Full write-up: [docs/memo.md](docs/memo.md) (one page: answer, three numbers, three recommendations, limitations).

| | |
|---|---|
| ![Scenario heatmap](docs/images/scenario_heatmap.png) | ![Tornado](docs/images/tornado.png) |
| ![Small-merchant fees by acquirer](docs/images/msf_by_acquirer.png) | ![Interchange vs new caps](docs/images/interchange_vs_caps.png) |

![Debit share trend](docs/images/debit_share_trend.png)

## Power BI report

Two pages built in Power BI on the same model numbers (details and checks in [dashboards/powerbi/README.md](dashboards/powerbi/README.md)).

![Power BI page 1: what the surcharge ban costs the illustrative merchant](dashboards/powerbi/exports/powerbi_page1_cafe_impact.png)

![Power BI page 2: card mix and small-merchant fees](dashboards/powerbi/exports/powerbi_page2_market_context.png)

## Tableau workbook

Two dashboards and four charts in Tableau Desktop on the same numbers, with dropdowns to pick a merchant profile. Open [dashboards/tableau/rba_cafe_card_cost.twbx](dashboards/tableau/rba_cafe_card_cost.twbx); details and checks in [dashboards/tableau/README.md](dashboards/tableau/README.md).

![Tableau dashboard 1: what the surcharge ban costs the illustrative merchant](dashboards/tableau/exports/tableau_dashboard1_cafe_impact.png)

![Tableau dashboard 2: card mix and small-merchant fees](dashboards/tableau/exports/tableau_dashboard2_market_context.png)

## What is in the repo

| Path | What it is |
|---|---|
| `docs/case_study.md` | Project overview: the answer and the skills map with artefacts |
| `docs/memo.md` | One-page recommendation memo for sales and partnership leads |
| `docs/pdf/` | The memo and the business analysis pack as A4 PDFs |
| `docs/requirements.md` | Problem statement, stakeholders, business questions Q0 to Q4, requirements register with acceptance criteria, scope, data inventory |
| `docs/data_dictionary.md` | Every field: definition, unit, RBA series ID or formula, evidence class |
| `docs/process_flows.md` | As-is and to-be merchant payment flow (Mermaid) |
| `docs/user_stories.md` | Five user stories with Given/When/Then acceptance criteria for a merchant card-cost calculator |
| `docs/sources.md`, `docs/figure_register.md` | Every source and every RBA figure, with location and effective date |
| `docs/decision_log.md` | What was decided, why, and the evidence |
| `sql/` | DuckDB SQL pipeline (6 scripts) |
| `python/` | Pipeline runner, Excel model builder, model verification, charts, docs export |
| `model/RBA_Cafe_Card_Cost_Model.xlsx` | Parameterised model: Inputs, Model, XLOOKUP Lookup, 27 Scenarios with heatmap, Sensitivity tornado, RBA_data, memo, raw RBA tables |
| `data/raw/` | RBA statistical tables as published (snapshot) |
| `data/processed/` | Analysis-ready CSV outputs of the SQL pipeline |
| `dashboards/powerbi/` | Two-page Power BI report: PNG and PDF exports, the semantic model as TMDL (tables, Power Query, DAX measures) and a README with checks |
| `dashboards/data/` | Dashboard-ready tables (Excel and CSV) used by Power BI and Tableau |
| `dashboards/tableau/` | Tableau workbook (.twbx and .twb) with two dashboards and four charts, PNG and PDF exports, CSV sources, the generator script and a README with checks |
| `showcase/` | Interactive project page: merchant cost calculator, scenario heatmap, tornado, RBA evidence charts, flows and memo. `standalone.html` opens in any browser with no build step |

## Method

```
RBA tables (C1.1, C2.1, C3, C10, C12)  ->  DuckDB SQL  ->  data/processed/*.csv  ->  Excel / Google Sheets model
            raw snapshot                 6 scripts            marts                   + Tableau + Power BI + memo
```

1. `sql/01_load_raw.sql`: table macros read the RBA CSV layout (metadata rows, then dated rows), UNPIVOT to a long table and JOIN each value to its series metadata.
2. `sql/02_card_mix_trends.sql`: monthly debit vs credit purchases and value acquired in Australia (including foreign-issued cards); window functions for the 12-month moving average, month-on-month and year-on-year change.
3. `sql/03_interchange_and_fees.sql`: parses C12 series IDs with a regular expression into network, origin, card type and channel; effective interchange = fees / value; merchant fees by card type (C3) and by acquirer and merchant size (C10), with GROUP BY medians.
4. `sql/04_model_inputs.sql`: one row per parameter with base, low and high values, evidence class (FACT, DERIVED, ASSUMPTION) and source ID.
5. `sql/05_scenarios.sql`: a table macro holds the cost formula; CROSS JOIN builds the 27 core scenarios (3 turnover x 3 card share x 3 pass-through) and 81 dashboard rows (x 3 surcharge levels). Also a national cross-check against the RBA's estimate.
6. `sql/06_sensitivity.sql`: one-at-a-time sensitivity for 11 parameters, ranked with a window function.

**Model formula** (annual, steady state with all caps in force):

```
saving rate   = credit share x max(0, credit IF before - 0.30%)
              + debit share  x max(0, debit IF before  - 0.16%)
              + foreign share x max(0, foreign IF before - 1.00%)
MSF after     = MSF before - pass-through x saving rate
net change    = card sales x MSF after - (card sales x MSF before - card sales x surcharge)
price rise    = net change / (turnover x (1 - card share x MSF after))
```

## Checks

- **Two independent implementations agree.** `python/verify_workbook.py` recalculates the Excel model with LibreOffice and compares it with the SQL engine: all 27 scenarios, the base case and all 11 sensitivity rows match to the cent.
- **National cross-check.** Applying the new caps to every Visa, Mastercard and eftpos transaction in C12 gives about A$1.07bn a year, 18% above the RBA's ~A$910m. The bottom-up figure is an upper bound because commercial credit (cap stays 0.8%) cannot be separated in C12.

## Run it

```bash
pip install -r requirements.txt
python python/run_pipeline.py      # SQL pipeline -> data/processed/*.csv
python python/build_workbook.py    # Excel model -> model/
python python/verify_workbook.py   # needs LibreOffice (soffice)
python python/make_charts.py       # docs/images/*.png
python python/export_docs.py       # docs/*.md from the model's text sheets
python python/make_pdfs.py         # docs/pdf/*.pdf, needs Chrome or Chromium
```

## Limitations

- "Before" interchange rates are network averages across all merchants, so the base case understates savings for small merchants; the high case uses the old caps.
- Annual steady state with all caps in force; no change in customer behaviour or card mix.
- Consumer cards only; commercial credit and American Express are excluded; debit modelled as a percentage of value.
- C10 and C12 hold one quarter of data so far (Jul to Sep 2026).
- Prior surcharge and pass-through are assumptions; these sources do not give a representative pre-ban surcharge rate for Sydney cafés.

## Tools

DuckDB SQL, Python (pandas, openpyxl, matplotlib), Excel and Google Sheets (XLOOKUP, named ranges, data validation, pivot table, conditional formatting), Tableau Desktop, Power BI, LibreOffice for automated recalculation.
