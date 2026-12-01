# Tableau workbook: Café card cost after the RBA surcharge ban

A Tableau Desktop workbook with two dashboards and four charts, built on the same numbers as the SQL pipeline, the Excel model and the Power BI report. Public RBA data and labelled assumptions only, not KPay data.

| Dashboard | What it shows |
|---|---|
| ![Dashboard 1: Cafe impact](exports/tableau_dashboard1_cafe_impact.png) | **Cafe impact: what the RBA surcharge ban costs a Sydney café.** Four parameter dropdowns (surcharge before, annual turnover, card share of sales, saving passed on), four KPI tiles, a turnover by pass-through heatmap for the selected surcharge and card share, and a low/high sensitivity tornado. |
| ![Dashboard 2: Market context](exports/tableau_dashboard2_market_context.png) | **Market context: card mix and small-merchant fees.** Debit share of card purchase value from August 2002 to September 2026 (monthly and 12-month average), and the average cost of card acceptance for small merchants at 12 large acquirers with reference lines at the median (1.025%) and the model's 1.4% plan. |

Each chart is also its own worksheet and export:

| Chart | Data source | Export |
|---|---|---|
| Scenario heatmap | Scenarios (81 rows) | [PNG](exports/tableau_chart_scenario_heatmap.png) |
| Sensitivity tornado | Tornado (11 inputs, low and high case) | [PNG](exports/tableau_chart_sensitivity_tornado.png) |
| Acquirer fees | Acquirers (12 rows, RBA C10) | [PNG](exports/tableau_chart_acquirer_fees.png) |
| Debit share trend | Card mix (290 months, RBA C1.1 and C2.1) | [PNG](exports/tableau_chart_debit_share_trend.png) |

## Files

| File | What it is |
|---|---|
| `rba_cafe_card_cost.twbx` | Packaged workbook: the workbook plus its four CSV files. Open this one. Exported from Tableau Desktop 2026.3 |
| `rba_cafe_card_cost.twb` | The same workbook as plain XML. It reads `data/` by a relative path, so keep it next to that folder |
| `data/scenarios.csv` | 81 scenarios: 3 surcharge levels x 3 turnovers x 3 card shares x 3 pass-through levels |
| `data/tornado_long.csv` | Change against the base café for each input's low and high case |
| `data/acquirers.csv` | Small-merchant fee by acquirer, Jul to Sep 2026 quarter |
| `data/cardmix_long.csv` | Debit share by month, monthly and 12-month average |
| `exports/tableau_dashboard1_cafe_impact.png`, `exports/tableau_dashboard2_market_context.png` | The two dashboards (1600 x 900 layout, exported at 3200 x 1800) |
| `exports/tableau_chart_*.png` | The four charts on their own (about 2500 x 1500) |
| `exports/tableau_dashboards_and_charts.pdf` | Six landscape pages printed to PDF from Tableau: the two dashboards, then the four charts |
| `build_twb.py` | Script that writes the CSV files and the `.twb` |

## Checks (default selection: 1.0% surcharge, Typical A$500k, 90% card, 50% passed on)

| Check | Value |
|---|---|
| Net annual change, base café | A$4,279 |
| Price rise needed to keep profit | 0.87% |
| Change per card order (A$20 ticket) | A$0.19 |
| Interchange saving passed on | A$221 |
| Heatmap, Small (A$250k), 0% / 50% / 100% passed on | A$2,250 / A$2,139 / A$2,029 |
| Heatmap, Typical (A$500k) | A$4,500 / A$4,279 / A$4,058 |
| Heatmap, Busy (A$1m) | A$9,000 / A$8,558 / A$8,115 |
| Tornado, surcharge previously charged | low case -A$4,500, high case +A$2,250 |
| Acquirer range | 0.79% (Westpac) to 1.47% (Square), median 1.025% |
| Debit share | 30.5% (Aug 2002) to 59.4% (Sep 2026), 12-month average 59.3% |

All of these are visible in the exports and match the Power BI report and `sql/05_scenarios.sql`.

## Open and use it

- Open `rba_cafe_card_cost.twbx` in Tableau Desktop or the free Tableau Public app.
- On **Cafe impact**, change the four dropdowns at the top. The KPI tiles follow all four; the heatmap follows surcharge and card share and shows every turnover and pass-through level at once.
- Hover any mark for its tooltip. **Market context** has no filters.

## How it is built

- Four text-file data sources, one per chart, with no joins.
- Four integer list parameters with display labels drive calculated filters on the scenarios table, so each KPI tile shows exactly one scenario.
- The heatmap uses Orange-Blue Diverging centred on zero: orange is a cost increase, blue a saving. The other charts use the default Tableau 10 palette, with a legend on every two-series chart.
- Every view is set to Fit Entire View, and the print setup is landscape.
- Sources and the "Public data only, not KPay data" line are in each dashboard footer.

## Rebuild

```
python3 dashboards/tableau/build_twb.py --data-dir data --out dashboards/tableau/rba_cafe_card_cost.twb
```

The script reads the tables in `dashboards/data/`, writes the CSV files to `dashboards/tableau/data/` and writes the workbook. The same inputs give the same file. Open the `.twb` in Tableau Desktop, then **File > Export Packaged Workbook** for a new `.twbx`.

## Publishing

The workbook is not on Tableau Public yet. Tableau Public saves to a public profile, so publishing is Owen's decision and needs his own Tableau Public sign-in. Once it is published, add the link here and in the main README.
