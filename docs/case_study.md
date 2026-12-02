# RBA card surcharge reform: a self-directed business analyst practice project

**Subtitle.** One regulatory change taken through the full business analysis cycle: stakeholders, requirements, process, data, model, dashboards and a one-page recommendation, all on public RBA data.

**Intro.** On 1 October 2026 the Reserve Bank of Australia removed card surcharges on eftpos, Mastercard and Visa and cut interchange caps. This project asks how an SME payments provider's sales and partnership teams should respond, and answers it the way a business analyst would: frame the question, map who is affected, write testable requirements, build the data and the model, check the numbers twice, and hand the decision makers one page. The worked example is an illustrative small merchant, modelled on a Sydney café. It is a self-directed practice project: no company commissioned it, and it uses public data only.

**Worked example naming.** First mention: "an illustrative small merchant, modelled on a Sydney café (A$500k turnover, 90% card sales, 1.4% single-rate plan, 1% surcharge before the ban, half of the interchange saving passed on)". After that: "the illustrative merchant". The project is about the reform and the provider's response; the merchant is the unit the numbers are worked on.

> Public RBA data only: Conclusions Paper (March 2026) and statistical tables C1.1, C2.1, C3, C10 and C12, snapshot 1 December 2026. Not KPay data. Not affiliated with KPay or the RBA. All amounts exclude GST.

## The answer

Small merchants that used to add a 1% card surcharge now pay more for card acceptance in all 27 scenarios tested. The illustrative merchant pays **A$4,279 a year more**: it loses A$4,500 of surcharge revenue and gains A$221 of lower fees (A$442 if the provider passes on the full interchange saving). Keeping profit unchanged needs a **0.87%** price rise. Moving the same merchant from its 1.4% plan to the median small-merchant fee (1.025%, range 0.79% to 1.47% across 12 large acquirers) saves **A$1,688 a year, 3.8 times** the reform saving, so a plan and pricing review is the strongest sales opening. If the merchant's 1.4% includes GST, that saving is about A$1,115 (2.5 times).

## Business analysis skills shown

Each row has a stable anchor for the web page.

| Anchor | Skill | What the project shows | Artefact |
|---|---|---|---|
| `problem-framing` | Problem framing and scope | One business question (Q0) split into four sub-questions (Q1 to Q4), each mapped to where it is answered, with in-scope and out-of-scope lists and stated assumptions. | [Requirements](requirements.md), sections A, C, E and F |
| `stakeholders` | Stakeholder analysis | Six stakeholder groups (provider sales and partnership leads, merchants, consumers, acquirers, card networks and issuers, the RBA) rated on influence and interest, with the decision each one needs from the analysis. | [Requirements](requirements.md), section B |
| `requirements` | Requirements and user stories | Ten requirements (functional, data, non-functional, business) with MoSCoW priority, acceptance criteria, source and status; five user stories with Given/When/Then criteria for a merchant card-cost calculator. | [Requirements](requirements.md) section D; [User stories](user_stories.md) |
| `process` | Process modelling | As-is and to-be merchant payment flow across six steps, marking every step that changes and the sales or onboarding touchpoint at each one. | [Process flows](process_flows.md) (Mermaid) |
| `regulatory-data` | Regulatory analysis and data sourcing | 18 figures from the RBA Conclusions Paper and statistical tables, each with its location, effective date and evidence class (FACT, DERIVED, ASSUMPTION); 14 registered sources; five RBA tables frozen as a dated snapshot. | [Figure register](figure_register.md); [Sources](sources.md); `data/raw/` |
| `data-model` | Data modelling and SQL | Six DuckDB scripts take the raw RBA layouts to analysis-ready tables: UNPIVOT, joins to series metadata, regular-expression parsing of series IDs, window functions for 12-month averages, and a table macro that holds the cost formula. Every field is defined in a data dictionary. | `sql/`; [Data dictionary](data_dictionary.md) |
| `model` | Financial modelling and scenario analysis | Parameterised Excel and Google Sheets model (XLOOKUP, named ranges, data validation); 27 core scenarios (81 with three surcharge levels) and an 11-input sensitivity tornado ranked by swing. | `model/RBA_Cafe_Card_Cost_Model.xlsx`; `sql/05_scenarios.sql`; `sql/06_sensitivity.sql` |
| `dashboards` | Dashboards and BI | Tableau workbook with two dashboards and four charts, and a two-page Power BI report with DAX measures and its semantic model in TMDL; both reconcile to the model's numbers. | `dashboards/tableau/`; `dashboards/powerbi/` |
| `verification` | Verification and quality control | The Excel model, recalculated in LibreOffice, matches the SQL engine to the cent on all 27 scenarios; a national cross-check gives A$1.07bn against the RBA's ~A$910m (18% higher, explained as an upper bound); an independent review found a fee-basis mismatch, now stated with a GST sensitivity and recorded in the decision log. | `python/verify_workbook.py`; [Decision log](decision_log.md) |
| `recommendation` | Recommendation and stakeholder communication | One-page memo for sales and partnership leads: one-line answer, three numbers, three prioritised recommendations and the limitations. | [Memo](memo.md); `docs/pdf/memo.pdf` |

## Documents for the page viewer

| File | Caption |
|---|---|
| `docs/pdf/memo.pdf` | One-page recommendation memo for an SME payments provider's sales and partnership leads. |
| `docs/pdf/ba_pack.pdf` | Business analysis pack: problem, stakeholders, business questions, requirements, process, user stories, model and verification. |
| `dashboards/tableau/exports/tableau_dashboards_and_charts.pdf` | Tableau: merchant impact and market context dashboards, then the four charts on their own. |
| `dashboards/powerbi/exports/powerbi_dashboard.pdf` | Power BI: the same analysis as a two-page report. |

The two dashboard PDFs and PNGs still carry the earlier titles ("What the RBA surcharge ban costs a Sydney café") and the "Typical (A$500k)" label. They are re-exported when the workbook goes to Tableau Public.
