"""
verify_workbook.py
Independent check: the Excel model and the DuckDB scenario engine must agree.

1. Copies model/RBA_Cafe_Card_Cost_Model.xlsx to a temp folder.
2. Rewrites XLOOKUP(a, b, c) as INDEX(c, MATCH(a, b, 0)) so that older
   LibreOffice builds (no XLOOKUP) can recalculate it. Logic is unchanged.
3. Recalculates headless with LibreOffice.
4. Compares Model (BASE), all 27 Scenarios rows and the Sensitivity table
   with data/processed/scenarios_27.csv and sensitivity_tornado.csv.

Usage:  python python/verify_workbook.py      (needs LibreOffice: soffice)
"""
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

import pandas as pd
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "model" / "RBA_Cafe_Card_Cost_Model.xlsx"
XL = re.compile(r"_xlfn\.XLOOKUP\(([^,()]+),([^,()]+),([^,()]+)\)")


def to_index_match(formula: str) -> str:
    return XL.sub(lambda m: f"INDEX({m.group(3)},MATCH({m.group(1)},{m.group(2)},0))", formula)


def main() -> int:
    tmp = Path(tempfile.mkdtemp())
    wb = load_workbook(SRC)
    n = 0
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for c in row:
                if isinstance(c.value, str) and "XLOOKUP" in c.value:
                    c.value = to_index_match(c.value)
                    n += 1
    work = tmp / "in" / SRC.name
    work.parent.mkdir()
    wb.save(work)
    out = tmp / "out"
    subprocess.run(["soffice", "--headless", "--calc", "--convert-to", "xlsx:Calc MS Excel 2007 XML",
                    "--outdir", str(out), str(work)], check=True, capture_output=True, timeout=300)
    calc = load_workbook(out / SRC.name, data_only=True)
    print(f"rewrote {n} XLOOKUP formulas, recalculated with LibreOffice")

    fails = 0
    s27 = pd.read_csv(ROOT / "data" / "processed" / "scenarios_27.csv").set_index("scenario_key")
    sc = calc["Scenarios"]
    checks = {"I": "card_sales", "M": "msf_after", "O": "net_change_annual", "Q": "price_change_required", "R": "change_per_card_order"}
    for r in range(5, 32):
        key = sc[f"B{r}"].value
        for col, field in checks.items():
            xv, sv = sc[f"{col}{r}"].value, s27.loc[key, field]
            tol = 1e-9 if field in ("msf_after", "price_change_required") else 0.005   # rates: 1e-9; A$: half a cent
            if not isinstance(xv, (int, float)) or abs(xv - sv) > tol:
                print(f"MISMATCH Scenarios {key} {field}: excel={xv} sql={sv}")
                fails += 1
    print(f"Scenarios: 27 rows x {len(checks)} fields checked")

    m = calc["Model"]
    base = s27.loc["T2-C2-P2"]
    for cell, field in {"B12": "card_sales", "F20": "wholesale_saving_rate", "C24": "msf_after",
                        "B27": "net_card_cost_before", "C27": "net_card_cost_after", "B31": "net_change_annual",
                        "B34": "price_change_required", "B33": "change_per_card_order"}.items():
        xv, sv = m[cell].value, base[field]
        ok = isinstance(xv, (int, float)) and abs(xv - sv) < 1e-6 * max(1, abs(sv))
        print(f"Model {cell:4s} {field:24s} excel={xv!s:>22} sql={sv!s:>22} {'OK' if ok else 'MISMATCH'}")
        fails += 0 if ok else 1

    tor = pd.read_csv(ROOT / "data" / "processed" / "sensitivity_tornado.csv").set_index("input_id")
    se = calc["Sensitivity"]
    for r in range(32, 43):
        pid = se[f"A{r}"].value
        for col, field in {"E": "net_change_at_low", "F": "net_change_at_high", "I": "swing"}.items():
            xv, sv = se[f"{col}{r}"].value, tor.loc[pid, field]
            if not isinstance(xv, (int, float)) or abs(xv - sv) > 0.005:
                print(f"MISMATCH Sensitivity {pid} {field}: excel={xv} sql={sv}")
                fails += 1
    print("Sensitivity: 11 parameters x 3 fields checked")

    errors = [(ws.title, c.coordinate, c.value) for ws in calc.worksheets for row in ws.iter_rows() for c in row
              if isinstance(c.value, str) and c.value.startswith("#") and c.value[1:4] in ("NAM", "REF", "VAL", "DIV", "N/A", "NUM")]
    for e in errors[:20]:
        print("ERROR CELL", e)
    fails += len(errors)
    shutil.rmtree(tmp, ignore_errors=True)
    print("RESULT:", "PASS" if fails == 0 else f"FAIL ({fails} issues)")
    return 0 if fails == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
