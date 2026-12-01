# Data dictionary

Every field used in the SQL marts, the model and the dashboards. Evidence: FACT (RBA document), DERIVED (computed from RBA statistics), ASSUMPTION, OUTPUT.

| Field | Table / sheet | Definition | Unit | RBA Series ID / formula | Evidence | Used by |
|---|---|---|---|---|---|---|
| period_end | card_mix_monthly | Last day of the month (or quarter) the observation covers | date | Column A of raw tables | FACT | REQ-06 |
| credit_purchases_value_m | card_mix_monthly | Value of credit and charge card purchases by Australian-issued cards | A$ million | CCCCSTPV (C1.1) | FACT | Trend view |
| credit_purchases_number_m | card_mix_monthly | Number of credit and charge card purchases | million | CCCCSTPN (C1.1, '000 / 1000) | FACT | Trend view |
| debit_purchases_value_m | card_mix_monthly | Value of debit card purchases by Australian-issued cards | A$ million | CDCPTTV (C2.1) | FACT | Trend view |
| debit_purchases_number_m | card_mix_monthly | Number of debit card purchases | million | CDCPTTN (C2.1) | FACT | Trend view |
| debit_share_value | card_mix_monthly | Debit share of debit + credit purchase value | share | CDCPTTV / (CDCPTTV + CCCCSTPV) | DERIVED | Tableau trend |
| debit_share_value_ma12 | card_mix_monthly | 12-month moving average of debit share (window function) | share | AVG() OVER (ORDER BY month ROWS 11 PRECEDING) | DERIVED | Tableau trend |
| debit_share_value_yoy | card_mix_monthly | Change in debit share vs same month last year | pp (share) | LAG(debit_share_value, 12) | DERIVED | Trend view |
| avg_ticket_debit / _credit | card_mix_monthly | Average purchase value per transaction | A$ | value / number | DERIVED | Context |
| foreign_share_acquired_value | card_mix_monthly | Share of value acquired in Australia that is on overseas-issued cards | share | (CCAQTFV + CDAQTICV) / (CCAQTTV + CDAQTTV) | DERIVED | P06 |
| mix_domestic_debit / _credit / mix_foreign | card_mix_latest12 | Card mix of value acquired in Australia, last 12 months | share | C1.1 CCAQTTV, CCAQTFV; C2.1 CDAQTTV, CDAQTICV | DERIVED | P04-P06 |
| effective_if_rate | interchange_rates | Interchange fees / transaction value, by network, origin, card type, channel | share | C12: CIC* / CTV* (e.g. CICVDCCP / CTVVDCCP) | DERIVED | P09, P11, P13 |
| if_cents_per_txn | interchange_rates | Interchange fees per transaction | cents | C12: CIC* / CTN* | DERIVED | Context |
| msf_small_total | msf_by_acquirer | Total merchant service fees for small merchants, per large acquirer | share | CMSFSTOT (C10) | FACT | P08 high, P16 |
| msf_small_cp_debit / _credit | msf_by_acquirer | Small-merchant MSF on domestic card-present debit / credit | share | CMSFSDPDD / CMSFSDPDC (C10) | FACT | Context |
| small_median | msf_small_merchant_summary | Median of msf_small_total across reporting acquirers | share | QUANTILE_CONT(0.5) | DERIVED | P16, plan review |
| msf_visa_credit etc. | msf_by_card_quarterly | Average MSF by card type, all merchants | share | CMFVCMS, CMFMCMS, CMFEPMS, CMFVDMS ... (C3) | FACT | Context |
| turnover | Inputs P01 / scenarios | Café annual sales incl. GST | A$ | Assumption (brief s3.3) | ASSUMPTION | Model |
| card_share | Inputs P02 / scenarios | Share of sales paid by card | share | Assumption | ASSUMPTION | Model |
| surcharge | Inputs P07 | Surcharge the café added to card payments before 1 Oct 2026 | share of card sales | Assumption (0 / 1 / 1.5%) | ASSUMPTION | Model |
| msf_before | Inputs P08 | Café's merchant service fee rate on a single-rate plan, excluding GST (same basis as C10) | share | 1.4%, inside the C10 range (Checkout.com 1.38%, Worldpay 1.46%, Square 1.47%); S01 Ch.6 gives about 1.4% as a small single-rate cost of acceptance, which can include terminal rental | ASSUMPTION | Model |
| cap_credit / cap_debit / cap_foreign | Inputs P10, P12, P14 | New interchange caps | share | S01 Ch.3; S03 Table 10 | FACT | Model |
| pass_through | Inputs P15 / scenarios | Share of the interchange saving the provider passes to the café | share | Assumption (0 / 50 / 100%) | ASSUMPTION | Model |
| card_sales | Model / scenarios | turnover x card_share | A$ | Formula | OUTPUT | REQ-01 |
| wholesale_saving_rate | Model F20 / scenarios | Sum over card types of mix x max(0, IF before - new cap) | share of card sales | Formula | OUTPUT | REQ-01 |
| msf_after | Model C24 / scenarios | msf_before - pass_through x wholesale_saving_rate | share | Formula | OUTPUT | REQ-01 |
| net_card_cost_before | Model B27 / scenarios | card_sales x msf_before - card_sales x surcharge | A$ a year | Formula | OUTPUT | REQ-01 |
| net_card_cost_after | Model C27 / scenarios | card_sales x msf_after (no surcharge) | A$ a year | Formula | OUTPUT | REQ-01 |
| net_change_annual | Model B31 / scenarios | net_card_cost_after - net_card_cost_before | A$ a year | Formula | OUTPUT | REQ-01, REQ-02 |
| price_change_required | Model B34 / scenarios | net_change / (turnover x (1 - card_share x msf_after)) | share of prices | Formula | OUTPUT | REQ-04 |
| change_per_card_order | Model B33 / scenarios | net_change / (card_sales / avg_ticket) | A$ per order | Formula | OUTPUT | Memo |
| scenario_key | Lookup / scenarios | T{turnover level}-C{card level}-P{pass-through level}, levels 1-3 | text | Lookup sheet | OUTPUT | REQ-02 |
