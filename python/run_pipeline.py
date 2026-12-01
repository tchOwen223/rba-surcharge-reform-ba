"""
run_pipeline.py
Runs the SQL pipeline (DuckDB) end to end and exports the analysis-ready
CSV files used by the Excel/Google Sheets model, Tableau and Power BI.

Usage (from the repo root):
    pip install duckdb pandas
    python python/run_pipeline.py

Steps
  1. sql/01_load_raw.sql            RBA CSVs -> tidy long table
  2. sql/02_card_mix_trends.sql     debit/credit trends, window functions
  3. sql/03_interchange_and_fees.sql effective interchange + MSF by merchant size
  4. sql/04_model_inputs.sql        base-case model inputs with source tags
  5. sql/05_scenarios.sql           27 core scenarios (+81 incl. surcharge level)
  6. sql/06_sensitivity.sql         one-at-a-time sensitivity (tornado)
  7. export marts to data/processed/*.csv
"""
from pathlib import Path
import sys

import duckdb

ROOT = Path(__file__).resolve().parents[1]
SQL_DIR = ROOT / "sql"
OUT_DIR = ROOT / "data" / "processed"

SQL_FILES = [
    "01_load_raw.sql",
    "02_card_mix_trends.sql",
    "03_interchange_and_fees.sql",
    "04_model_inputs.sql",
    "05_scenarios.sql",
    "06_sensitivity.sql",
]

EXPORTS = {
    # table name                      -> csv file
    "mart_card_mix_monthly":           "card_mix_monthly.csv",
    "mart_card_mix_latest12":          "card_mix_latest12.csv",
    "mart_interchange_rates":          "interchange_rates_sep2026.csv",
    "mart_if_rates_model":             "interchange_rates_model.csv",
    "mart_msf_by_card_quarterly":      "msf_by_card_quarterly.csv",
    "mart_small_merchant_msf":         "msf_by_acquirer_sep2026.csv",
    "mart_small_merchant_msf_summary": "msf_small_merchant_summary.csv",
    "model_inputs":                    "model_inputs.csv",
    "scenarios_27":                    "scenarios_27.csv",
    "scenarios_81":                    "scenarios_81.csv",
    "sensitivity_tornado":             "sensitivity_tornado.csv",
    "validation_national":             "validation_national.csv",
}


def split_statements(sql: str):
    """Split a SQL script on semicolons that are outside quotes, dropping -- comments."""
    stmts, buf, in_str, i = [], [], False, 0
    while i < len(sql):
        ch = sql[i]
        if not in_str and sql.startswith("--", i):          # line comment
            i = sql.find("\n", i)
            i = len(sql) if i == -1 else i
            continue
        if ch == "'":
            in_str = not in_str
        if ch == ";" and not in_str:
            stmts.append("".join(buf).strip())
            buf = []
        else:
            buf.append(ch)
        i += 1
    stmts.append("".join(buf).strip())
    return [s for s in stmts if s]


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(ROOT / "rba.duckdb"))
    # relative paths inside the SQL are resolved from the repo root
    import os
    os.chdir(ROOT)
    for name in SQL_FILES:
        print(f"\n=== {name}")
        for stmt in split_statements((SQL_DIR / name).read_text()):
            rel = con.sql(stmt)
            if rel is not None and stmt.lstrip().upper().startswith(("SELECT", "FROM", "WITH")):
                print(rel.df().to_string(index=False, max_colwidth=40))
    for table, fname in EXPORTS.items():
        con.sql(f"COPY {table} TO '{(OUT_DIR / fname).as_posix()}' (HEADER, DELIMITER ',')")
        n = con.sql(f"SELECT count(*) FROM {table}").fetchall()[0][0]
        print(f"exported {table:34s} -> data/processed/{fname} ({n} rows)")
    con.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
