# Power BI report: Cafe card cost after the RBA surcharge ban

A two-page Power BI report built in the Power BI Service (browser) on a semantic model named **RBA cafe card cost**. Public RBA data and labelled assumptions only, not KPay data.

| Page | What it shows |
|---|---|
| ![Page 1](exports/powerbi_page1_cafe_impact.png) | **What the RBA surcharge ban costs a Sydney café.** Four tile slicers (surcharge before, annual turnover, card share, share of the interchange saving passed on), four KPI cards, a turnover by pass-through matrix with background colour scale, a low/high sensitivity bar chart and a "How to read this page" note. |
| ![Page 2](exports/powerbi_page2_market_context.png) | **Market context: card mix and small-merchant fees.** Debit share of card purchase value from August 2002 to September 2026 (monthly and 12-month average) and small-merchant fees at 12 large acquirers with reference lines at the median (1.025%) and the model's 1.4% plan. |

## Files

| File | What it is |
|---|---|
| `exports/powerbi_page1_cafe_impact.png` | Page 1, 1920 x 1080, captured from the live report in reading view |
| `exports/powerbi_page2_market_context.png` | Page 2, 1920 x 1080 |
| `exports/powerbi_dashboard.pdf` | Both pages in one PDF (16:9 pages) |
| `semantic-model.tmdl` | The full semantic model as a TMDL script: four tables, Power Query (M) sources, column formats, sort orders and DAX measures |
| `../data/RBA_powerbi_data.xlsx` | The same four tables as an Excel file, for Power BI Desktop |

## Checks (default selection: 1.0% surcharge, A$500k, 90% card, 50% passed on)

| Check | Value |
|---|---|
| Net annual change, base café | A$4,279 |
| Price rise needed | 0.87% |
| Change per card order (A$20 ticket) | A$0.19 |
| Interchange saving passed on | A$221 |
| Matrix, A$250k and 0% passed on | A$2,250 |
| No surcharge, A$1m, 95% card, 100% passed on (scenario S1-T3-C3-P3) | -A$934 |
| Acquirer range | 0.79% (Westpac) to 1.47% (Square) |
| Debit share | 30.5% (Aug 2002) to 59.4% (Sep 2026), 12-month average 59.3% |

The first five are visible in the page 1 export, the last two on page 2.
The model numbers match the SQL pipeline (`sql/05_scenarios.sql`) and the Excel model.

## Model

Four tables, no relationships (each visual reads one table):

- **Scenarios** (81 rows): every combination of 3 surcharge levels, 3 turnovers, 3 card shares and 3 pass-through levels, computed in Power Query from the same formula as the SQL macro. Constants: wholesale saving rate SR = 0.00098281727869 (0.098 percentage points on the base card mix), plan MSF = 1.4%, average ticket A$20.
- **Acquirers** (12 rows): RBA table C10, total MSF for small merchants, Jul to Sep 2026 quarter.
- **CardMix** (290 months): debit share of card purchase value from RBA C1.1 and C2.1, with the 12-month moving average.
- **Tornado** (11 inputs): change against the base café when one input moves to its low or high case.

DAX measures (display folder KPIs):

```
Net annual change            = SUM ( Scenarios[net_change_annual] )
Price rise needed            = DIVIDE ( SUM ( Scenarios[net_change_annual] ),
                                 SUMX ( Scenarios, Scenarios[turnover] * ( 1 - Scenarios[card_share] * Scenarios[msf_after] ) ) )
Change per card order        = DIVIDE ( SUM ( Scenarios[net_change_annual] ), SUM ( Scenarios[card_sales] ) / 20 )
Interchange saving passed on = SUM ( Scenarios[interchange_saving_passed] )
Surcharge revenue lost       = SUM ( Scenarios[surcharge_revenue_lost] )
Selected scenario            = SELECTEDVALUE ( Scenarios[scenario_id], "Pick one value in each slicer" )
Low case / High case         = SUM ( Tornado[delta_low] ) / SUM ( Tornado[delta_high] )
```

## Getting the native files

The report lives in Owen's Power BI workspace (school account), so the native files are downloaded from there:

- **.pbix:** open the report, then **File > Download this file > A copy of your report and data (.pbix)**.
- **Native PDF or PowerPoint:** **Export > PDF** (or PowerPoint) from the report toolbar.
- **Share link:** **Share** gives a link for people in the same organisation. "Publish to web" needs a tenant admin setting and makes the report public, so it is Owen's decision.

## Rebuild from scratch

1. In Power BI (Service or Desktop), create a semantic model, open **TMDL view**, paste `semantic-model.tmdl` and **Apply**. Or import `../data/RBA_powerbi_data.xlsx` and add the measures above.
2. Page 1 (16:9): four tile slicers on the `Scenarios` label columns (single select), four cards on the KPI measures, a matrix (rows Annual turnover, columns Saving passed on, value Net annual change with a background colour scale) and a clustered bar chart on `Tornado` (Input, Low case, High case, filtered to swing > 0).
3. Page 2: a line chart on `CardMix` (month, both debit share columns) and a bar chart on `Acquirers` (Acquirer, Small-merchant fee) with two constant reference lines at 1.025% and 1.4%.
4. Footer text on each page: sources (RBA Conclusions Paper March 2026; tables C1.1, C2.1, C10, C12) and "Public data only, not KPay data."
