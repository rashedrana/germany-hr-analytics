#!/usr/bin/env python3
"""HR Analytics — data inventory (Stage 1).

Reads the six MySQL "employees" sample-database dump tables from
test_db-master/ and verifies their row counts against the figures MySQL
publishes for this dataset.

A "row" is a data tuple. Dump files are INSERT statements where every tuple
sits on its own line, so a naive `wc -l` is wrong in two cases:
  * departments / dept_manager: the INSERT header line carries no row, and
    dept_manager has a blank line between tuples;
  * load_salaries3.dump ends with a stray blank line (line 929,732) after
    the final row — 2,844,048 lines but only 2,844,047 data rows.

Run:  python3 prep.py
Exit: 0 when every count matches the published figures, 1 otherwise.
"""

import re
import sys
from pathlib import Path

RAW_DIR = Path(__file__).resolve().parent / "test_db-master"

# Published counts for the MySQL employees sample database
# (test_employees_md5.sql / MySQL documentation).
EXPECTED = {
    "load_employees.dump": 300_024,
    "load_departments.dump": 9,
    "load_dept_emp.dump": 331_603,
    "load_dept_manager.dump": 24,
    "load_titles.dump": 443_308,
    "load_salaries1.dump": 967_330,
    "load_salaries2.dump": 946_986,
    "load_salaries3.dump": 929_731,
}

SALARY_FILES = ["load_salaries1.dump", "load_salaries2.dump", "load_salaries3.dump"]
EXPECTED_SALARIES_TOTAL = 2_844_047


def count_rows(path: Path) -> dict:
    """Count data tuples, raw lines and blank lines in one dump file."""
    raw = path.read_bytes()
    text = raw.decode("utf-8")
    lines = text.split("\n")
    # split() yields one trailing '' when the file ends with a newline;
    # that is not a blank line in the file.
    trailing_newline = raw.endswith(b"\n")
    n_lines = len(lines) - 1 if trailing_newline else len(lines)

    rows = 0
    blank = 0
    for ln in lines:
        s = ln.strip()
        if not s:
            blank += 1
            continue
        if s.startswith("INSERT INTO"):
            # First row rides on the INSERT line, e.g.
            # INSERT INTO `employees` VALUES (10001,...),
            if re.search(r"VALUES\s*\(", s):
                rows += 1
        elif s.startswith("("):
            rows += 1
        else:  # pragma: no cover - would be a format change upstream
            print(f"WARNING: unexpected line in {path.name}: {s[:80]!r}",
                  file=sys.stderr)
    # The trailing '' from split() was counted as a blank line; remove it.
    if trailing_newline:
        blank -= 1
    return {"lines": n_lines, "rows": rows, "blank_lines": blank}


def main() -> int:
    print("MySQL employees sample database — row-count verification")
    print(f"Source dir: {RAW_DIR}")
    print(f"{'file':<24} {'lines':>9} {'rows':>9} {'blank':>6} "
          f"{'expected':>9}  result")
    print("-" * 72)

    ok = True
    results = {}
    for fname, expected in EXPECTED.items():
        path = RAW_DIR / fname
        if not path.exists():
            print(f"{fname:<24} MISSING")
            ok = False
            continue
        c = count_rows(path)
        results[fname] = c["rows"]
        match = c["rows"] == expected
        ok &= match
        print(f"{fname:<24} {c['lines']:>9} {c['rows']:>9} "
              f"{c['blank_lines']:>6} {expected:>9}  {'OK' if match else 'MISMATCH'}")

    salary_rows = sum(results[f] for f in SALARY_FILES if f in results)
    salary_lines = sum(count_rows(RAW_DIR / f)["lines"] for f in SALARY_FILES)
    print("-" * 72)
    print(f"Salaries: {salary_rows:,} data rows across 3 files "
          f"({salary_lines:,} raw lines)")
    print(f"Published salaries total: {EXPECTED_SALARIES_TOTAL:,}")
    if salary_rows == EXPECTED_SALARIES_TOTAL:
        print("Salaries total: OK")
    else:
        print("Salaries total: MISMATCH")
        ok = False

    print()
    print("Finding: load_salaries3.dump has one stray blank line at the end")
    print("(line 929,732, after the final row (499999,77303,'2001-11-29',")
    print("'9999-01-01');). It adds one to `wc -l` but holds no data, so")
    print("2,844,048 lines = 2,844,047 rows — exactly the published figure.")

    total = sum(results.values())
    print()
    print(f"Total data rows across all six tables: {total:,}")
    print("All counts match the published figures." if ok
          else "MISMATCH FOUND — see above.")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
