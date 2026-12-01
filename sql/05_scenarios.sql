-- =====================================================================
-- 05_scenarios.sql
-- Scenario engine: the same formulas as the Excel "Model" sheet, run for
--   * 27 core scenarios = turnover (3) x card share (3) x pass-through (3)
--   * 81 dashboard rows  = the 27 x prior surcharge level (0%, 1%, 1.5%)
-- All other parameters stay at their base value (see model_inputs).
-- Annualised, steady state with every cap in force (domestic caps from
-- 1 Oct 2026, foreign-card cap from 1 Apr 2027).
-- Outputs: scenarios_27, scenarios_81, validation_national
-- =====================================================================

-- Core cost function as a table macro so scenarios and sensitivity share it
CREATE OR REPLACE MACRO cafe_model(t, c, pt, s, mix_cr, mix_fx, ifc, ifd, iff, msf, tkt) AS TABLE
WITH x AS (
    SELECT t AS turnover, c AS card_share, pt AS pass_through, s AS surcharge,
           mix_cr AS mix_credit, mix_fx AS mix_foreign, 1 - mix_cr - mix_fx AS mix_debit,
           ifc AS if_credit_before, ifd AS if_debit_before, iff AS if_foreign_before,
           msf AS msf_before, tkt AS avg_ticket,
           b.cap_credit, b.cap_debit, b.cap_foreign
    FROM base b
),
y AS (
    SELECT *,
        turnover * card_share                                         AS card_sales,
        greatest(if_credit_before  - cap_credit,  0)                  AS saving_credit,
        greatest(if_debit_before   - cap_debit,   0)                  AS saving_debit,
        greatest(if_foreign_before - cap_foreign, 0)                  AS saving_foreign
    FROM x
),
z AS (
    SELECT *,
        mix_credit * saving_credit + mix_debit * saving_debit + mix_foreign * saving_foreign AS wholesale_saving_rate,
        card_sales * msf_before                                       AS msf_cost_before,
        card_sales * surcharge                                        AS surcharge_revenue_before
    FROM y
),
w AS (
    SELECT *,
        msf_before - pass_through * wholesale_saving_rate             AS msf_after,
        msf_cost_before - surcharge_revenue_before                    AS net_card_cost_before
    FROM z
)
SELECT *,
    card_sales * msf_after                                            AS net_card_cost_after,
    card_sales * msf_after - net_card_cost_before                     AS net_change_annual,
    (card_sales * msf_after - net_card_cost_before) / turnover        AS net_change_pct_turnover,
    -- price rise on ALL sales that keeps profit unchanged (extra card sales also pay MSF)
    (card_sales * msf_after - net_card_cost_before)
        / (turnover * (1 - card_share * msf_after))                   AS price_change_required,
    (card_sales * msf_after - net_card_cost_before) / (card_sales / avg_ticket) AS change_per_card_order,
    card_sales * pass_through * wholesale_saving_rate                 AS interchange_saving_passed
FROM w;

CREATE OR REPLACE TABLE dim_turnover AS SELECT * FROM (VALUES (1, 250000.0, 'Small (A$250k)'), (2, 500000.0, 'Typical (A$500k)'), (3, 1000000.0, 'Busy (A$1m)')) v(t_idx, turnover, turnover_label);
CREATE OR REPLACE TABLE dim_card     AS SELECT * FROM (VALUES (1, 0.80, '80% card'), (2, 0.90, '90% card'), (3, 0.95, '95% card')) v(c_idx, card_share, card_label);
CREATE OR REPLACE TABLE dim_pass     AS SELECT * FROM (VALUES (1, 0.0, '0% passed on'), (2, 0.5, '50% passed on'), (3, 1.0, '100% passed on')) v(p_idx, pass_through, pass_label);
CREATE OR REPLACE TABLE dim_surch    AS SELECT * FROM (VALUES (1, 0.0, 'No surcharge'), (2, 0.010, '1.0% surcharge'), (3, 0.015, '1.5% surcharge')) v(s_idx, surcharge, surcharge_label);

CREATE OR REPLACE TABLE scenarios_81 AS
SELECT
    printf('S%d-T%d-C%d-P%d', s.s_idx, t.t_idx, c.c_idx, p.p_idx)       AS scenario_id,
    t.turnover_label, c.card_label, p.pass_label, s.surcharge_label,
    m.*
FROM dim_turnover t
CROSS JOIN dim_card c
CROSS JOIN dim_pass p
CROSS JOIN dim_surch s
CROSS JOIN base b,
LATERAL cafe_model(t.turnover, c.card_share, p.pass_through, s.surcharge,
                   b.mix_credit, b.mix_foreign, b.if_credit_before, b.if_debit_before,
                   b.if_foreign_before, b.msf_before, b.avg_ticket) m
ORDER BY s.s_idx, t.t_idx, c.c_idx, p.p_idx;

-- The 27 core scenarios use the base surcharge (P07 = 1.0%): a cafe that used to surcharge
CREATE OR REPLACE TABLE scenarios_27 AS
SELECT row_number() OVER (ORDER BY scenario_id) AS scenario_no,
       replace(scenario_id, 'S2-', '') AS scenario_key, *
FROM scenarios_81
WHERE surcharge = (SELECT surcharge FROM base);

-- Sanity check against the RBA's national estimate (~$910m/yr lower wholesale costs):
-- apply the new caps to every Visa/Mastercard/eftpos transaction in the C12 data.
CREATE OR REPLACE TABLE validation_national AS
WITH r AS (
    SELECT card_origin, card_type, network,
           transaction_value_k * 4 / 1e6 AS value_bn_pa,             -- quarter x 4
           effective_if_rate
    FROM mart_interchange_rates WHERE channel = 'Total'
)
SELECT card_origin, card_type,
       sum(value_bn_pa)                                                         AS value_bn_pa,
       sum(value_bn_pa * effective_if_rate) / sum(value_bn_pa)                  AS avg_if_rate_before,
       sum(value_bn_pa * greatest(effective_if_rate -
            CASE WHEN card_origin = 'International' THEN 0.010
                 WHEN card_type = 'Credit' THEN 0.003 ELSE 0.0016 END, 0)) * 1000 AS est_saving_m_pa,
       'Upper bound: assumes every rate falls to the cap on average; commercial credit (cap stays 0.8%) not separable in C12' AS note
FROM r
GROUP BY card_origin, card_type
ORDER BY card_origin, card_type;

SELECT scenario_no, scenario_key, turnover_label, card_label, pass_label,
       round(net_change_annual) AS net_change_annual, round(price_change_required * 100, 2) AS price_rise_pct
FROM scenarios_27;
SELECT *, (SELECT sum(est_saving_m_pa) FROM validation_national) AS total_m_pa FROM validation_national;
