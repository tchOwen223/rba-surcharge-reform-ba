# Raw data: RBA statistical tables (snapshot)

Files in this folder are the Reserve Bank of Australia's statistical tables exactly as published, saved on **1 December 2026** so the analysis can be reproduced. The RBA revises these tables; re-download them from https://www.rba.gov.au/statistics/tables/ to refresh, then rerun `python python/run_pipeline.py`.

| File | RBA table | Used for |
|---|---|---|
| `c1.1-aggregate.csv` | C1.1 Credit and Charge Cards: Original Series: Aggregate Data | Credit purchases; value acquired in Australia incl. overseas-issued cards |
| `c2.1-aggregate.csv` | C2.1 Debit Cards: Original Series | Debit purchases; value acquired in Australia incl. overseas-issued cards |
| `c3-data.csv` | C3 Average Merchant Fees for Debit, Credit and Charge Cards | Average merchant fee by card type |
| `c10-data.csv` | C10 Large Acquirer Merchant Service Fees | Fees by acquirer and merchant size (first release: Sep-2026 quarter) |
| `c12-interchange-fees-visa.csv`, `-mastercard.csv`, `-eftpos.csv` | C12 Interchange Fees | Interchange fees, value and number by card type and channel (Sep-2026 quarter) |

Source: Reserve Bank of Australia. Public data. Not KPay data.
