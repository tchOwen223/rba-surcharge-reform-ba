-- =====================================================================
-- 06_sensitivity.sql
-- One-at-a-time sensitivity for the base cafe (A$500k, 90% card, 50%
-- pass-through, 1% prior surcharge): each parameter moves to its low and
-- high value while everything else stays at base. Feeds the tornado chart.
-- Output: sensitivity_tornado
-- =====================================================================

CREATE OR REPLACE TABLE sensitivity_cases AS
WITH b AS (FROM base),
cases AS (
    SELECT i.input_id, i.parameter, side, val
    FROM model_inputs i,
         (VALUES ('low'), ('high')) s(side),
         LATERAL (SELECT CASE side WHEN 'low' THEN i.low ELSE i.high END AS val)
    WHERE i.input_id IN ('P01','P02','P03','P05','P06','P07','P08','P09','P11','P13','P15')
)
SELECT c.input_id, c.parameter, c.side, c.val, m.net_change_annual, m.price_change_required
FROM cases c, b,
LATERAL cafe_model(
    CASE WHEN c.input_id = 'P01' THEN c.val ELSE b.turnover END,
    CASE WHEN c.input_id = 'P02' THEN c.val ELSE b.card_share END,
    CASE WHEN c.input_id = 'P15' THEN c.val ELSE b.pass_through END,
    CASE WHEN c.input_id = 'P07' THEN c.val ELSE b.surcharge END,
    CASE WHEN c.input_id = 'P05' THEN c.val ELSE b.mix_credit END,
    CASE WHEN c.input_id = 'P06' THEN c.val ELSE b.mix_foreign END,
    CASE WHEN c.input_id = 'P09' THEN c.val ELSE b.if_credit_before END,
    CASE WHEN c.input_id = 'P11' THEN c.val ELSE b.if_debit_before END,
    CASE WHEN c.input_id = 'P13' THEN c.val ELSE b.if_foreign_before END,
    CASE WHEN c.input_id = 'P08' THEN c.val ELSE b.msf_before END,
    CASE WHEN c.input_id = 'P03' THEN c.val ELSE b.avg_ticket END) m;

CREATE OR REPLACE TABLE sensitivity_tornado AS
WITH base_result AS (
    SELECT m.net_change_annual AS base_net_change, m.price_change_required AS base_price_change
    FROM base b, LATERAL cafe_model(b.turnover, b.card_share, b.pass_through, b.surcharge, b.mix_credit,
                                    b.mix_foreign, b.if_credit_before, b.if_debit_before,
                                    b.if_foreign_before, b.msf_before, b.avg_ticket) m
)
SELECT s.input_id, s.parameter,
       max(CASE WHEN side = 'low'  THEN val END)                AS low_value,
       max(CASE WHEN side = 'high' THEN val END)                AS high_value,
       any_value(br.base_net_change)                            AS base_net_change,
       max(CASE WHEN side = 'low'  THEN net_change_annual END)  AS net_change_at_low,
       max(CASE WHEN side = 'high' THEN net_change_annual END)  AS net_change_at_high,
       abs(max(CASE WHEN side = 'high' THEN net_change_annual END)
         - max(CASE WHEN side = 'low' THEN net_change_annual END)) AS swing,
       max(CASE WHEN side = 'low'  THEN price_change_required END) AS price_change_at_low,
       max(CASE WHEN side = 'high' THEN price_change_required END) AS price_change_at_high,
       rank() OVER (ORDER BY abs(max(CASE WHEN side = 'high' THEN net_change_annual END)
                               - max(CASE WHEN side = 'low' THEN net_change_annual END)) DESC) AS swing_rank
FROM sensitivity_cases s, base_result br
GROUP BY s.input_id, s.parameter
ORDER BY swing DESC;

SELECT swing_rank, parameter, round(net_change_at_low) AS at_low, round(base_net_change) AS base,
       round(net_change_at_high) AS at_high, round(swing) AS swing
FROM sensitivity_tornado ORDER BY swing_rank;
