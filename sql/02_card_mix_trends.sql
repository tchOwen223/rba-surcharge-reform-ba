-- =====================================================================
-- 02_card_mix_trends.sql
-- Monthly debit vs credit trends (RBA C1.1 and C2.1).
-- Shows: JOIN (credit x debit by month), window functions (12-month
-- moving average, month-on-month and year-on-year change).
-- Output: mart_card_mix_monthly
-- =====================================================================

CREATE OR REPLACE TABLE mart_card_mix_monthly AS
WITH wide AS (
    -- one row per month; pivot the series we need with conditional aggregation
    SELECT period_end,
           -- issuer side: purchases by Australian-issued cards
           max(CASE WHEN series_id = 'CCCCSTPV' THEN value END)          AS credit_purchases_value_m,   -- $ million
           max(CASE WHEN series_id = 'CCCCSTPN' THEN value END) / 1000.0 AS credit_purchases_number_m,  -- '000 -> million
           max(CASE WHEN series_id = 'CDCPTTV'  THEN value END)          AS debit_purchases_value_m,    -- $ million
           max(CASE WHEN series_id = 'CDCPTTN'  THEN value END)          AS debit_purchases_number_m,   -- already million
           -- acquirer side: transactions acquired in Australia (incl. foreign-issued cards)
           max(CASE WHEN series_id = 'CCAQTTV'  THEN value END)          AS credit_acquired_value_m,
           max(CASE WHEN series_id = 'CCAQTFV'  THEN value END)          AS credit_acquired_foreign_value_m,
           max(CASE WHEN series_id = 'CDAQTTV'  THEN value END)          AS debit_acquired_value_m,
           max(CASE WHEN series_id = 'CDAQTICV' THEN value END)          AS debit_acquired_foreign_value_m
    FROM fact_rba_series
    WHERE table_id IN ('C1.1', 'C2.1')
    GROUP BY period_end
),
calc AS (
    SELECT *,
           debit_purchases_value_m / nullif(debit_purchases_value_m + credit_purchases_value_m, 0)       AS debit_share_value,
           debit_purchases_number_m / nullif(debit_purchases_number_m + credit_purchases_number_m, 0)    AS debit_share_number,
           debit_purchases_value_m  / nullif(debit_purchases_number_m, 0)                                AS avg_ticket_debit,
           credit_purchases_value_m / nullif(credit_purchases_number_m, 0)                               AS avg_ticket_credit,
           (credit_acquired_foreign_value_m + debit_acquired_foreign_value_m)
               / nullif(credit_acquired_value_m + debit_acquired_value_m, 0)                             AS foreign_share_acquired_value
    FROM wide
    WHERE debit_purchases_value_m IS NOT NULL AND credit_purchases_value_m IS NOT NULL
)
SELECT *,
       avg(debit_share_value) OVER (ORDER BY period_end ROWS BETWEEN 11 PRECEDING AND CURRENT ROW) AS debit_share_value_ma12,
       debit_share_value - lag(debit_share_value, 1)  OVER (ORDER BY period_end)                  AS debit_share_value_mom,
       debit_share_value - lag(debit_share_value, 12) OVER (ORDER BY period_end)                  AS debit_share_value_yoy,
       (debit_purchases_value_m + credit_purchases_value_m)
         / lag(debit_purchases_value_m + credit_purchases_value_m, 12) OVER (ORDER BY period_end) - 1 AS card_value_growth_yoy
FROM calc
ORDER BY period_end;

-- Latest 12 months: the card mix used as the model base case
CREATE OR REPLACE TABLE mart_card_mix_latest12 AS
WITH last12 AS (
    SELECT * FROM mart_card_mix_monthly
    WHERE credit_acquired_value_m IS NOT NULL
    QUALIFY row_number() OVER (ORDER BY period_end DESC) <= 12
)
SELECT min(period_end) AS from_month,
       max(period_end) AS to_month,
       sum(debit_acquired_value_m  - debit_acquired_foreign_value_m)  / sum(debit_acquired_value_m + credit_acquired_value_m) AS mix_domestic_debit,
       sum(credit_acquired_value_m - credit_acquired_foreign_value_m) / sum(debit_acquired_value_m + credit_acquired_value_m) AS mix_domestic_credit,
       sum(debit_acquired_foreign_value_m + credit_acquired_foreign_value_m) / sum(debit_acquired_value_m + credit_acquired_value_m) AS mix_foreign,
       sum(debit_purchases_value_m) / sum(debit_purchases_number_m)   AS avg_ticket_debit,
       sum(credit_purchases_value_m) / sum(credit_purchases_number_m) AS avg_ticket_credit,
       sum(debit_acquired_value_m + credit_acquired_value_m)          AS acquired_value_12m_m
FROM last12;

SELECT * FROM mart_card_mix_latest12;
