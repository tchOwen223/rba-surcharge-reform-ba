-- =====================================================================
-- 01_load_raw.sql
-- Load the RBA statistical tables (CSV, as published by the RBA) into
-- tidy "long" tables: one row per period x series (x entity for C10).
--
-- Input : data/raw/*.csv  (snapshot taken 2026-12-01, see data/raw/README.md)
-- Output: fact_rba_series   (period_end, table_id, series_id, title, units, entity, value)
--         dim_rba_series    (table_id, series_id, title, units)
-- Engine: DuckDB >= 1.1   Run from the repo root:  duckdb rba.duckdb < sql/01_load_raw.sql
-- =====================================================================

-- RBA CSVs have ~9 metadata rows (Title, Description, Frequency, Type, Units,
-- Source, Publication date, Series ID) above the data, and some titles contain
-- line breaks inside quotes, so the file is read as text and reshaped in SQL.
CREATE OR REPLACE MACRO rba_raw(p) AS TABLE
    SELECT * FROM read_csv(p, header = false, all_varchar = true,
                           null_padding = true, parallel = false);

-- Accept ISO dates (snapshot) and the RBA's own formats (fresh downloads).
CREATE OR REPLACE MACRO rba_date(x) AS
    CAST(coalesce(try_strptime(x, '%Y-%m-%d'),
                  try_strptime(x, '%d-%b-%Y'),
                  try_strptime(x, '%d/%m/%Y')) AS DATE);

-- Reshape one RBA table to long format.
--   meta  : column -> title / units / series id   (GROUP BY on the metadata rows)
--   facts : UNPIVOT of the dated data rows, joined back to meta on column name
CREATE OR REPLACE MACRO rba_long(p, tid) AS TABLE
WITH raw AS (FROM rba_raw(p)),
meta_long AS (
    UNPIVOT (SELECT * FROM raw WHERE column00 IN ('Title', 'Units', 'Series ID'))
    ON COLUMNS(* EXCLUDE column00) INTO NAME col VALUE txt
),
meta AS (
    SELECT col,
           max(CASE WHEN column00 = 'Series ID' THEN txt END) AS series_id,
           max(CASE WHEN column00 = 'Title'     THEN regexp_replace(txt, '\s+', ' ', 'g') END) AS title,
           max(CASE WHEN column00 = 'Units'     THEN txt END) AS units
    FROM meta_long
    GROUP BY col
),
data_rows AS (
    SELECT rba_date(column00) AS period_end, column01 AS entity_text, *
    FROM raw
    WHERE rba_date(column00) IS NOT NULL
),
facts AS (
    UNPIVOT (SELECT * EXCLUDE (column00) FROM data_rows)
    ON COLUMNS(* EXCLUDE (period_end, entity_text)) INTO NAME col VALUE val
)
SELECT f.period_end,
       tid                         AS table_id,
       m.series_id,
       m.title,
       m.units,
       CASE WHEN tid = 'C10' THEN f.entity_text END AS entity,
       TRY_CAST(f.val AS DOUBLE)  AS value
FROM facts f
JOIN meta  m USING (col)
WHERE TRY_CAST(f.val AS DOUBLE) IS NOT NULL;

CREATE OR REPLACE TABLE fact_rba_series AS
          FROM rba_long('data/raw/c1.1-aggregate.csv',               'C1.1')
UNION ALL FROM rba_long('data/raw/c2.1-aggregate.csv',               'C2.1')
UNION ALL FROM rba_long('data/raw/c3-data.csv',                      'C3')
UNION ALL FROM rba_long('data/raw/c10-data.csv',                     'C10')
UNION ALL FROM rba_long('data/raw/c12-interchange-fees-visa.csv',       'C12-Visa')
UNION ALL FROM rba_long('data/raw/c12-interchange-fees-mastercard.csv', 'C12-Mastercard')
UNION ALL FROM rba_long('data/raw/c12-interchange-fees-eftpos.csv',     'C12-eftpos');

CREATE OR REPLACE TABLE dim_rba_series AS
SELECT table_id, series_id, any_value(title) AS title, any_value(units) AS units,
       min(period_end) AS first_period, max(period_end) AS last_period, count(*) AS n_obs
FROM fact_rba_series
GROUP BY table_id, series_id;

-- Row-count check (printed when run from the CLI)
SELECT table_id, count(DISTINCT series_id) AS series, count(*) AS observations,
       min(period_end) AS first_period, max(period_end) AS last_period
FROM fact_rba_series GROUP BY table_id ORDER BY table_id;
