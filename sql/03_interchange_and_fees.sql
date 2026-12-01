-- =====================================================================
-- 03_interchange_and_fees.sql
-- Effective interchange rates (RBA C12, Sep-2026 quarter, first release)
-- and merchant service fees (C3 quarterly history, C10 by acquirer and
-- merchant size). Shows: regex parsing of series IDs, GROUP BY, self-join
-- (fee / value), and percentile aggregates.
-- Outputs: mart_interchange_rates, mart_msf_by_card_quarterly,
--          mart_small_merchant_msf, mart_small_merchant_msf_summary
-- =====================================================================

-- C12 series IDs encode the dimensions, e.g. CICVDCCP =
--   C | IC (interchange fees) | V (Visa) | D (domestic) | C (credit) | CP (card present)
CREATE OR REPLACE TABLE stg_c12 AS
SELECT period_end, series_id, value,
       regexp_extract(series_id, '^C(IC|TV|TN)([VME])([DI])([DC])(CP|CNP)?(T)?$', 1) AS metric,
       CASE regexp_extract(series_id, '^C(IC|TV|TN)([VME])', 2)
            WHEN 'V' THEN 'Visa' WHEN 'M' THEN 'Mastercard' WHEN 'E' THEN 'eftpos' END     AS network,
       CASE regexp_extract(series_id, '^C(IC|TV|TN)([VME])([DI])', 3)
            WHEN 'D' THEN 'Domestic' ELSE 'International' END                               AS card_origin,
       CASE regexp_extract(series_id, '^C(IC|TV|TN)([VME])([DI])([DC])', 4)
            WHEN 'D' THEN 'Debit & prepaid' ELSE 'Credit' END                               AS card_type,
       coalesce(nullif(regexp_extract(series_id, '^C(IC|TV|TN)([VME])([DI])([DC])(CP|CNP)?', 5), ''), 'Total') AS channel,
       regexp_extract(series_id, '(T)$', 1) = 'T' AND length(series_id) > 8                AS tokenised_subset
FROM fact_rba_series
WHERE table_id LIKE 'C12-%';

CREATE OR REPLACE TABLE mart_interchange_rates AS
SELECT period_end, network, card_origin, card_type, channel,
       sum(CASE WHEN metric = 'IC' THEN value END)                     AS interchange_fees_k,     -- $ thousand
       sum(CASE WHEN metric = 'TV' THEN value END)                     AS transaction_value_k,    -- $ thousand
       sum(CASE WHEN metric = 'TN' THEN value END)                     AS transaction_number_k,   -- thousand
       sum(CASE WHEN metric = 'IC' THEN value END)
         / nullif(sum(CASE WHEN metric = 'TV' THEN value END), 0)      AS effective_if_rate,      -- fraction of value
       sum(CASE WHEN metric = 'IC' THEN value END) * 1000 * 100
         / nullif(sum(CASE WHEN metric = 'TN' THEN value END) * 1000, 0) AS if_cents_per_txn,
       sum(CASE WHEN metric = 'TV' THEN value END)
         / nullif(sum(CASE WHEN metric = 'TN' THEN value END), 0)      AS avg_ticket
FROM stg_c12
WHERE NOT tokenised_subset
GROUP BY ALL
HAVING sum(CASE WHEN metric = 'TV' THEN value END) > 0
ORDER BY card_origin, card_type, network, channel;

-- Network-weighted card-present rates used by the model (Visa + Mastercard + eftpos)
CREATE OR REPLACE TABLE mart_if_rates_model AS
SELECT card_origin, card_type,
       sum(interchange_fees_k) / sum(transaction_value_k) AS effective_if_rate_cp,
       sum(transaction_value_k) * 4 / 1e6                 AS annualised_value_bn   -- quarter x 4, $ billion
FROM mart_interchange_rates
WHERE channel = 'CP'
GROUP BY card_origin, card_type
ORDER BY card_origin, card_type;

-- C3: quarterly average merchant service fees by card type (all merchants)
CREATE OR REPLACE TABLE mart_msf_by_card_quarterly AS
SELECT period_end,
       max(CASE WHEN series_id = 'CMFEPMS'  THEN value END) / 100 AS msf_eftpos_debit,
       max(CASE WHEN series_id = 'CMFVDMS'  THEN value END) / 100 AS msf_visa_debit,
       max(CASE WHEN series_id = 'CMFMDMS'  THEN value END) / 100 AS msf_mastercard_debit,
       max(CASE WHEN series_id = 'CMFVCMS'  THEN value END) / 100 AS msf_visa_credit,
       max(CASE WHEN series_id = 'CMFMCMS'  THEN value END) / 100 AS msf_mastercard_credit,
       max(CASE WHEN series_id = 'CMFVCIMS' THEN value END) / 100 AS msf_visa_credit_international,
       max(CASE WHEN series_id = 'CMFMCIMS' THEN value END) / 100 AS msf_mastercard_credit_international,
       max(CASE WHEN series_id = 'CMFCAEMS' THEN value END) / 100 AS msf_amex
FROM fact_rba_series
WHERE table_id = 'C3'
GROUP BY period_end
ORDER BY period_end;

-- C10: merchant service fees by large acquirer and merchant size (Sep-2026 quarter)
CREATE OR REPLACE TABLE mart_small_merchant_msf AS
SELECT period_end, entity AS acquirer,
       max(CASE WHEN series_id = 'CMSFATOT'   THEN value END) / 100 AS msf_all_direct_total,
       max(CASE WHEN series_id = 'CMSFSTOT'   THEN value END) / 100 AS msf_small_total,
       max(CASE WHEN series_id = 'CMSFMTOT'   THEN value END) / 100 AS msf_medium_total,
       max(CASE WHEN series_id = 'CMSFSDPDD'  THEN value END) / 100 AS msf_small_cp_debit,
       max(CASE WHEN series_id = 'CMSFSDPDC'  THEN value END) / 100 AS msf_small_cp_credit,
       max(CASE WHEN series_id = 'CMSFSID'    THEN value END) / 100 AS msf_small_intl_debit,
       max(CASE WHEN series_id = 'CMSFSIC'    THEN value END) / 100 AS msf_small_intl_credit
FROM fact_rba_series
WHERE table_id = 'C10'
GROUP BY period_end, entity
ORDER BY msf_small_total DESC NULLS LAST;

CREATE OR REPLACE TABLE mart_small_merchant_msf_summary AS
SELECT period_end,
       count(msf_small_total)                         AS acquirers_reporting_small,
       min(msf_small_total)                           AS small_min,
       quantile_cont(msf_small_total, 0.5)            AS small_median,
       avg(msf_small_total)                           AS small_mean,
       max(msf_small_total)                           AS small_max,
       max(msf_small_total) - min(msf_small_total)    AS small_spread,
       quantile_cont(msf_all_direct_total, 0.5)       AS all_direct_median,
       quantile_cont(nullif(msf_small_cp_debit, 0), 0.5)  AS small_cp_debit_median,   -- zeros = no small CP merchants
       quantile_cont(nullif(msf_small_cp_credit, 0), 0.5) AS small_cp_credit_median,
       quantile_cont(nullif(msf_small_intl_credit, 0), 0.5) AS small_intl_credit_median
FROM mart_small_merchant_msf
WHERE msf_small_total > 0
GROUP BY period_end;

SELECT * FROM mart_if_rates_model;
SELECT * FROM mart_small_merchant_msf_summary;
