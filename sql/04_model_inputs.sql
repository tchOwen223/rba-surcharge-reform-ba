-- =====================================================================
-- 04_model_inputs.sql
-- One row per model parameter: base / low / high value, unit, evidence
-- type and source. FACT = quoted from an RBA document; DERIVED = computed
-- here from RBA statistics; ASSUMPTION = model input chosen for the
-- scenario design (brief S00 s3.3), to be replaced when better data exists.
-- Output: model_inputs
-- =====================================================================

CREATE OR REPLACE TABLE model_inputs AS
WITH mix AS (FROM mart_card_mix_latest12),
ifr AS (
    SELECT
        max(CASE WHEN card_origin = 'Domestic'      AND card_type = 'Credit'          THEN effective_if_rate_cp END) AS if_dom_credit,
        max(CASE WHEN card_origin = 'Domestic'      AND card_type = 'Debit & prepaid' THEN effective_if_rate_cp END) AS if_dom_debit,
        sum(CASE WHEN card_origin = 'International' THEN effective_if_rate_cp * annualised_value_bn END)
          / sum(CASE WHEN card_origin = 'International' THEN annualised_value_bn END)                                  AS if_foreign
    FROM mart_if_rates_model
),
net AS (   -- network-level extremes for low/high ranges
    SELECT
        min(CASE WHEN card_origin = 'Domestic' AND card_type = 'Credit' AND channel = 'CP' THEN effective_if_rate END) AS if_dom_credit_min,
        min(CASE WHEN card_origin = 'Domestic' AND card_type = 'Debit & prepaid' AND channel = 'CP' THEN effective_if_rate END) AS if_dom_debit_min,
        min(CASE WHEN card_origin = 'International' AND channel = 'CP' THEN effective_if_rate END) AS if_foreign_min,
        max(CASE WHEN card_origin = 'International' AND channel = 'CP' THEN effective_if_rate END) AS if_foreign_max
    FROM mart_interchange_rates
),
msf AS (FROM mart_small_merchant_msf_summary)
SELECT * FROM (VALUES
  ('P01','Annual turnover (A$)',                     500000.0, 250000.0, 1000000.0, 'A$',        'ASSUMPTION','S00','Brief s3.3 scenario values 250k / 500k / 1m'),
  ('P02','Card share of sales',                      0.90,     0.80,     0.95,      'share',     'ASSUMPTION','S00; S01 Ch.2','Brief s3.3. Context: cash fell to ~15% of in-person transactions in 2025 (RBA Consumer Payments Survey, quoted in S01 Ch.2)'),
  ('P03','Average ticket (A$)',                      20.0,     15.0,     25.0,      'A$',        'ASSUMPTION','S00','Brief s3.3. Only drives per-order KPIs; fees are % of value in the base case'),
  ('P07','Surcharge previously charged on card sales',0.010,   0.0,      0.015,     'share',     'ASSUMPTION','S00; S03 s8.3','Brief s3.3 (0% / 1% / 1.5%). 85% of small merchants did not surcharge (S03 s8.3); these sources do not give a representative pre-ban surcharge rate'),
  ('P08','MSF before reform, single-rate plan',      0.014,    0.009,    0.0147,    'share',     'ASSUMPTION','S01 Ch.6; S11','1.4% excluding GST, same basis as C10 (net of rebates and GST, excludes terminal hire), inside the C10 range of Checkout.com 1.38%, Worldpay 1.46%, Square 1.47%. S01 Ch.6 gives about 1.4% as a small single-rate cost of acceptance, which can include terminal rental. If it includes GST, the plan-review saving is about A$1,115. Low = unblended plan 0.9% (S01 Ch.6); High = highest large-acquirer small-merchant MSF, Sep-2026 qtr (C10)'),
  ('P10','New cap: domestic consumer credit IF',     0.003,    0.003,    0.003,     'share',     'FACT','S01 Ch.3; S03 Table 10','0.3% from 1 Oct 2026, benchmark abolished (commercial credit stays 0.8%)'),
  ('P12','New cap: domestic debit IF (ad valorem)',  0.0016,   0.0016,   0.0016,    'share',     'FACT','S01 Ch.3; S03 Table 10','8c or 0.16% from 1 Oct 2026 (was 10c or 0.2%); 8c benchmark retained'),
  ('P14','New cap: foreign-issued card IF',          0.010,    0.010,    0.010,     'share',     'FACT','S01 Ch.3; S03 Table 10','1.0% from 1 Apr 2027 (previously unregulated)'),
  ('P15','Pass-through of IF savings to the cafe',   0.50,     0.0,      1.0,       'share',     'ASSUMPTION','S00; S03 s8.2','Brief s3.3 (0 / 50 / 100%). Unblended plans pass through automatically; single-rate plans depend on the provider. RBA will publish pass-through by 30 Jan 2027')
) v(input_id, parameter, base, low, high, unit, evidence, source_id, note)
UNION ALL
SELECT 'P05','Card mix: domestic credit share of card value', mix_domestic_credit, 0.307, 0.45, 'share', 'DERIVED','S08; S09',
       'Last 12 months to ' || strftime(to_month,'%b-%Y') || ', value acquired in Australia (C1.1 CCAQTTV-CCAQTFV). Low = merchant-level debit share 66.1% (S01 Ch.2) less foreign; high = assumption for a CBD cafe'
FROM mix
UNION ALL
SELECT 'P06','Card mix: foreign-issued share of card value', mix_foreign, 0.01, 0.10, 'share', 'DERIVED','S08; S09',
       'Last 12 months, (CCAQTFV + CDAQTICV) / acquired value. RBA: ~3% of transactions (S01 Ch.3). High 10% = assumption for a tourist precinct'
FROM mix
UNION ALL
SELECT 'P04','Card mix: domestic debit share (residual)', 1 - mix_domestic_credit - mix_foreign, NULL, NULL, 'share', 'DERIVED','S08; S09','1 - credit - foreign'
FROM mix
UNION ALL
SELECT 'P09','IF before: domestic credit, card-present', if_dom_credit, if_dom_credit_min, 0.008, 'share', 'DERIVED','S12; S13; S01 Ch.3',
       'Visa+Mastercard CP interchange / CP value, Sep-2026 qtr (C12). All-merchant average, so conservative for a small cafe; high = old 0.8% cap (RBA: small merchants pay at or near caps)'
FROM ifr, net
UNION ALL
SELECT 'P11','IF before: domestic debit, card-present', if_dom_debit, if_dom_debit_min, 0.002, 'share', 'DERIVED','S12; S13; S14; S01 Ch.3',
       'Visa+Mastercard+eftpos CP interchange / CP value, Sep-2026 qtr (C12). High = old 0.2% ad-valorem cap'
FROM ifr, net
UNION ALL
SELECT 'P13','IF before: foreign-issued, card-present', if_foreign, if_foreign_min, if_foreign_max, 'share', 'DERIVED','S12; S13',
       'Visa+Mastercard international CP interchange / CP value, Sep-2026 qtr (C12)'
FROM ifr, net
UNION ALL
SELECT 'P16','Benchmark: median small-merchant MSF (large acquirers)', small_median, small_min, small_max, 'share', 'DERIVED','S11',
       'Median of 12 large acquirers, total MSF for small merchants, Sep-2026 qtr (C10). Used for the plan-review comparison'
FROM msf
ORDER BY input_id;

-- Convenience: base values as a single-row table for the scenario engine
CREATE OR REPLACE TABLE base AS
SELECT
    max(CASE WHEN input_id='P01' THEN base END) AS turnover,
    max(CASE WHEN input_id='P02' THEN base END) AS card_share,
    max(CASE WHEN input_id='P03' THEN base END) AS avg_ticket,
    max(CASE WHEN input_id='P04' THEN base END) AS mix_debit,
    max(CASE WHEN input_id='P05' THEN base END) AS mix_credit,
    max(CASE WHEN input_id='P06' THEN base END) AS mix_foreign,
    max(CASE WHEN input_id='P07' THEN base END) AS surcharge,
    max(CASE WHEN input_id='P08' THEN base END) AS msf_before,
    max(CASE WHEN input_id='P09' THEN base END) AS if_credit_before,
    max(CASE WHEN input_id='P10' THEN base END) AS cap_credit,
    max(CASE WHEN input_id='P11' THEN base END) AS if_debit_before,
    max(CASE WHEN input_id='P12' THEN base END) AS cap_debit,
    max(CASE WHEN input_id='P13' THEN base END) AS if_foreign_before,
    max(CASE WHEN input_id='P14' THEN base END) AS cap_foreign,
    max(CASE WHEN input_id='P15' THEN base END) AS pass_through,
    max(CASE WHEN input_id='P16' THEN base END) AS msf_median_small
FROM model_inputs;

SELECT input_id, parameter, round(base, 5) AS base, round(low, 5) AS low, round(high, 5) AS high, evidence FROM model_inputs;
