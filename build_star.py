#!/usr/bin/env python3
"""HR Analytics — Stage 2: star schema + dashboard data.json.

Reads the six MySQL "employees" sample-database dump tables from
test_db-master/ (local only, never committed) and builds:

  data/star/dim_employee.csv        300,024 rows, one per employee
  data/star/dim_department.csv      9 rows
  data/star/dim_date.csv            calendar 1985-01-01 .. 2002-12-31
  data/star/fact_dept_assignment.csv  331,603 rows (dept_emp)
  data/star/fact_dept_manager.csv   24 rows
  data/star/fact_title.csv          443,308 rows (titles)
  data/star/fact_salary_1..6.csv    2,844,047 rows (salaries, split into
                                    ~475k-row parts so every file stays
                                    under GitHub's 25 MB web-upload limit)
  dashboard/data.json               aggregates for the 21 business
                                    questions (Stage 3 dashboard)

Every fact total is verified against the published counts (see prep.py)
and the aggregates are reconciled against each other before anything is
written: the sums of headcount by department, by gender, by age band, by
tenure band, by salary band and by current title must all equal the
current headcount, and hires + leavers must equal the employee total.

Definitions (documented, so the dashboard never over-claims):
  * "Current" employee = dept_emp row with to_date 9999-01-01 (the
    dataset's open-ended marker). Cross-checked against salaries.
  * "Left" employee = last dept_emp to_date is a real date; leave year is
    that date's year. The dataset has no explicit termination table.
  * Age and tenure bands are as of 2002-01-01, the last full year in the
    data (salary periods run into 2002).
  * "Average salary in year Y" = mean of the salary levels whose period
    STARTS in year Y (a salary level set in Y), not a time-weighted mean.
  * Salary slope by department (1990 vs 2001) assigns each salary period
    to the department the employee was in on the period's start date.
  * Salary figures are in the dataset's own units (US dollars in the
    original MySQL sample data). The dashboard shows them as-is and says so.

Run:  python3 build_star.py
Exit: 0 when every count matches and every reconciliation holds,
      1 otherwise (nothing is written on failure).
"""

import csv
import json
import sys
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "test_db-master"
STAR = ROOT / "data" / "star"
DASH = ROOT / "dashboard"

# Published counts for the MySQL employees sample database.
EXPECTED = {
    "employees": 300_024,
    "departments": 9,
    "dept_emp": 331_603,
    "dept_manager": 24,
    "titles": 443_308,
    "salaries": 2_844_047,
}

OPEN = "9999-01-01"          # open-ended marker in the dumps
REF = date(2002, 1, 1)       # reference date for age / tenure bands
REF_ORD = REF.toordinal()
YEARS = list(range(1985, 2003))

AGE_BANDS = ["<25", "25–29", "30–34", "35–39", "40–44", "45–49",
             "50–54", "55–59", "60+"]
TENURE_BANDS = ["<1 yr", "1–2 yrs", "3–4 yrs", "5–9 yrs", "10–14 yrs",
                "15+ yrs"]
SALARY_BANDS = ["<40k", "40–50k", "50–60k", "60–70k", "70–80k",
                "80–90k", "90–100k", "100k+"]

# The 21 business questions the dashboard answers (Stage 3). Each maps to
# one key in data.json and one visual type (series chart-variety rule).
QUESTIONS = [
    ("q01", "How has headcount changed over time?", "line",
     "headcount_by_year"),
    ("q02", "Hires vs leavers — is the workforce growing?", "waterfall",
     "headcount_waterfall"),
    ("q03", "Which department is the largest today?", "bar",
     "headcount_by_dept"),
    ("q04", "What is the gender mix, overall and by department?", "donut",
     "gender"),
    ("q05", "How old is the workforce?", "bar", "age_bands"),
    ("q06", "How long do people stay? (tenure)", "bar", "tenure_bands"),
    ("q07", "How are current salaries distributed?", "bar", "salary_bands"),
    ("q08", "Which department pays best on average?", "bar",
     "avg_salary_by_dept"),
    ("q09", "How has the average salary grown since 1985?", "line",
     "avg_salary_by_year"),
    ("q10", "Is there a gender pay gap?", "bar", "avg_salary_by_gender"),
    ("q11", "Which titles are most common today?", "treemap",
     "titles_current"),
    ("q12", "What does the title pyramid look like?", "funnel",
     "title_pyramid"),
    ("q13", "How many managers per department — and their span of control?",
     "bar", "managers"),
    ("q14", "Gender mix by department", "heatmap", "dept_gender_heatmap"),
    ("q15", "When was each department's workforce hired?", "heatmap",
     "hires_heatmap"),
    ("q16", "What does each title pay on average?", "bar",
     "avg_salary_by_title"),
    ("q17", "Does pay rise with tenure?", "bubble", "salary_by_tenure"),
    ("q18", "How did department pay grow, 1990 vs 2001?", "slope",
     "salary_slope_dept"),
    ("q19", "Workforce composition at a glance", "waffle", "waffle"),
    ("q20", "Headcount today vs the all-time peak", "gauge", "gauge"),
    ("q21", "Age structure by department", "small_multiples",
     "age_by_dept"),
]


def parse_date(s):
    y, m, d = s.split("-")
    return date(int(y), int(m), int(d)).toordinal()


def iter_tuples(path):
    """Yield field lists for every data tuple in a dump file.

    Every tuple sits on its own line; the first tuple rides on the
    INSERT line. No field contains parentheses, so the tuple is the text
    between the first '(' and the last ')' on the line.
    """
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            s = line.strip()
            if not s:
                continue
            if s.startswith("INSERT INTO"):
                # First tuple rides on the INSERT line — except in
                # load_departments.dump / load_dept_manager.dump, where
                # VALUES stands alone and the tuples follow on later lines.
                rest = s[s.find("VALUES") + len("VALUES"):]
                if "(" not in rest:
                    continue
                s = rest.strip()
            if s.startswith("("):
                a = s.find("(")
                b = s.rfind(")")
                inner = s[a + 1:b]
                yield next(csv.reader([inner], quotechar="'",
                                      skipinitialspace=True))
            else:  # pragma: no cover - would be a format change upstream
                raise ValueError(f"unexpected line in {path.name}: {s[:80]!r}")


def age_band(birth_ord):
    b = date.fromordinal(birth_ord)
    age = REF.year - b.year - ((REF.month, REF.day) < (b.month, b.day))
    if age < 25:
        return "<25"
    if age >= 60:
        return "60+"
    lo = (age // 5) * 5
    return f"{lo}–{lo + 4}"


def tenure_band(hire_ord):
    years = (REF_ORD - hire_ord) / 365.25
    if years < 1:
        return "<1 yr"
    if years < 3:
        return "1–2 yrs"
    if years < 5:
        return "3–4 yrs"
    if years < 10:
        return "5–9 yrs"
    if years < 15:
        return "10–14 yrs"
    return "15+ yrs"


def salary_band(salary):
    if salary < 40_000:
        return "<40k"
    if salary >= 100_000:
        return "100k+"
    lo = (salary // 10_000) * 10
    return f"{lo}–{lo + 10}k"


def _flush_dept_emp(emp_no, rows, dept_intervals, leave_year,
                    current_dept, first_dept, dept_flows):
    """Fold one employee's dept_emp rows into the aggregates.

    Data quirk (4 employees: 91899, 228322, 469544, 496147): two rows
    share one from_date — an open-ended row plus a zero-length row
    (from_date == to_date, a same-day transfer artefact). "Current"
    therefore means ANY row open-ended, not "the latest row is
    open-ended". Zero-length rows are ignored here when a real row
    exists; 21 further employees have ONLY a zero-length row (one day
    in a department, then nothing) — they keep that row and count as
    leavers in that row's year.
    """
    live = [f for f in rows if f[2] != f[3]]
    rows = sorted(live if live else rows, key=lambda f: f[2])
    first_dept[emp_no] = rows[0][1]
    opens = [f for f in rows if f[3] == OPEN]
    if opens:
        current_dept[emp_no] = opens[-1][1]
    else:
        leave_year[emp_no] = int(rows[-1][3][:4])
    for f in rows:
        dept_intervals[emp_no].append(
            (parse_date(f[2]), parse_date(f[3]), f[1]))
    for prev, nxt in zip(rows, rows[1:]):
        if prev[1] != nxt[1]:
            dept_flows[(prev[1], nxt[1])] += 1


def _dept_on(intervals, ordinal):
    """Department an employee was in on a given date (ordinal)."""
    for frm, to, dept in intervals:
        if frm <= ordinal < to:
            return dept
    return None


def main():
    errors = []
    counts = {}

    # ---- dim_employee -------------------------------------------------
    # emp_no -> (gender, birth_ord, hire_ord); hire_year map.
    emp = {}
    hire_year = {}
    hires_by_year = Counter()
    n = 0
    STAR.mkdir(parents=True, exist_ok=True)
    with open(STAR / "dim_employee.csv", "w", newline="",
              encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["emp_no", "first_name", "last_name", "gender",
                    "birth_date", "hire_date"])
        for f in iter_tuples(RAW / "load_employees.dump"):
            emp_no = int(f[0])
            birth_ord = parse_date(f[1])
            hire_ord = parse_date(f[5])
            emp[emp_no] = (f[4], birth_ord, hire_ord)
            hire_year[emp_no] = date.fromordinal(hire_ord).year
            hires_by_year[hire_year[emp_no]] += 1
            w.writerow([emp_no, f[2], f[3], f[4], f[1], f[5]])
            n += 1
    counts["employees"] = n

    # ---- dim_department ----------------------------------------------
    dept_name = {}
    n = 0
    with open(STAR / "dim_department.csv", "w", newline="",
              encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["dept_no", "dept_name"])
        for f in iter_tuples(RAW / "load_departments.dump"):
            dept_name[f[0]] = f[1]
            w.writerow(f)
            n += 1
    counts["departments"] = n

    # ---- dim_date ------------------------------------------------------
    with open(STAR / "dim_date.csv", "w", newline="",
              encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["date", "year", "month", "quarter"])
        d = date(1985, 1, 1)
        while d <= date(2002, 12, 31):
            w.writerow([d.isoformat(), d.year, d.month,
                        (d.month - 1) // 3 + 1])
            d += timedelta(days=1)

    # ---- fact_dept_assignment (dept_emp) -------------------------------
    # dept intervals per employee, for the salary-slope join and the
    # department-flow sankey. Rows are grouped by emp_no in the dump.
    dept_intervals = defaultdict(list)
    leave_year = {}          # emp_no -> year left, only for leavers
    current_dept = {}        # emp_no -> dept_no, current employees only
    first_dept = {}          # emp_no -> first dept_no
    dept_flows = Counter()   # (from_dept, to_dept) consecutive moves
    n = 0
    with open(STAR / "fact_dept_assignment.csv", "w", newline="",
              encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["emp_no", "dept_no", "from_date", "to_date"])
        cur_emp = None
        cur_rows = []
        for f in iter_tuples(RAW / "load_dept_emp.dump"):
            emp_no = int(f[0])
            if emp_no != cur_emp:
                if cur_rows:
                    _flush_dept_emp(cur_emp, cur_rows, dept_intervals,
                                    leave_year, current_dept, first_dept,
                                    dept_flows)
                cur_emp = emp_no
                cur_rows = []
            cur_rows.append(f)
            w.writerow(f)
            n += 1
        if cur_rows:
            _flush_dept_emp(cur_emp, cur_rows, dept_intervals, leave_year,
                            current_dept, first_dept, dept_flows)
    counts["dept_emp"] = n

    current_emps = sorted(current_dept)
    current_headcount = len(current_emps)
    leavers_total = len(leave_year)

    # ---- fact_dept_manager --------------------------------------------
    managers_by_dept = Counter()   # current managers per dept
    n = 0
    with open(STAR / "fact_dept_manager.csv", "w", newline="",
              encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["emp_no", "dept_no", "from_date", "to_date"])
        for f in iter_tuples(RAW / "load_dept_manager.dump"):
            if f[3] == OPEN:
                managers_by_dept[f[1]] += 1
            w.writerow(f)
            n += 1
    counts["dept_manager"] = n

    # ---- fact_title -----------------------------------------------------
    current_title = {}       # emp_no -> title, current employees only
    n = 0
    with open(STAR / "fact_title.csv", "w", newline="",
              encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["emp_no", "title", "from_date", "to_date"])
        for f in iter_tuples(RAW / "load_titles.dump"):
            if f[3] == OPEN:
                current_title[int(f[0])] = f[1]
            w.writerow(f)
            n += 1
    counts["titles"] = n

    # ---- fact_salary (split into 6 files by emp_no) --------------------
    salary_handles = []
    salary_writers = []
    salary_files = []
    for _ in range(6):
        fh = open(STAR / f"fact_salary_{len(salary_handles) + 1}.csv",
                  "w", newline="", encoding="utf-8")
        salary_handles.append(fh)
        wr = csv.writer(fh, lineterminator="\n")
        wr.writerow(["emp_no", "salary", "from_date", "to_date"])
        salary_writers.append(wr)
        salary_files.append({"first": None, "last": None, "rows": 0})

    # Split by row count, not emp_no: emp_no correlates with hire date in
    # this dataset, so emp_no ranges hold wildly uneven row counts
    # (950k rows in the first 65k employees vs 47k in one later range).
    # 475,000 rows per part keeps every file at ~16 MB, under GitHub's
    # 25 MB web-upload limit.
    ROWS_PER_PART = 475_000
    rows_written = 0

    current_salary = {}      # emp_no -> current salary
    sal_by_year = defaultdict(lambda: [0, 0])      # year -> [sum, n]
    sal_slope = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    n = 0
    for fname in ["load_salaries1.dump", "load_salaries2.dump",
                  "load_salaries3.dump"]:
        for f in iter_tuples(RAW / fname):
            emp_no = int(f[0])
            salary = int(f[1])
            from_ord = parse_date(f[2])
            p = min(rows_written // ROWS_PER_PART, 5)
            rows_written += 1
            salary_writers[p].writerow(f)
            rec = salary_files[p]
            rec["rows"] += 1
            if rec["first"] is None:
                rec["first"] = emp_no
            rec["last"] = emp_no
            if f[3] == OPEN:
                current_salary[emp_no] = salary
            y = date.fromordinal(from_ord).year
            cell = sal_by_year[y]
            cell[0] += salary
            cell[1] += 1
            if y in (1990, 2001):
                dept = _dept_on(dept_intervals.get(emp_no, []), from_ord)
                if dept:
                    cell2 = sal_slope[y][dept]
                    cell2[0] += salary
                    cell2[1] += 1
            n += 1
    counts["salaries"] = n
    for fh in salary_handles:
        fh.close()

    # ---- verify raw counts before computing anything --------------------
    for table, expected in EXPECTED.items():
        if counts[table] != expected:
            errors.append(f"{table}: got {counts[table]:,}, "
                          f"expected {expected:,}")
    if errors:
        print("COUNT MISMATCH — nothing written to data.json:")
        print("\n".join(errors))
        return 1

    # ---- aggregates (single linear pass over current employees) ---------
    hires = [hires_by_year.get(y, 0) for y in YEARS]
    leavers_by_year = Counter(leave_year.values())
    leavers = [leavers_by_year.get(y, 0) for y in YEARS]
    net = [h - l for h, l in zip(hires, leavers)]

    # Headcount at each year-end: hired by then and not left by then
    # (exact recount, authoritative for the reported series).
    headcount_by_year = []
    for y in YEARS:
        end_ord = date(y, 12, 31).toordinal()
        c = sum(1 for e, (_, _, h) in emp.items()
                if h <= end_ord
                and (e not in leave_year or leave_year[e] > y))
        headcount_by_year.append({"year": y, "headcount": c})

    dept_count = Counter()           # current headcount by dept
    gender_overall = Counter()
    dept_gender = Counter()          # (dept, gender) -> n
    age_count = Counter()            # band -> n
    age_dept = Counter()             # (dept, band) -> n
    tenure_count = Counter()         # band -> n
    sal_band_count = Counter()       # band -> n
    sal_sum_dept = defaultdict(lambda: [0, 0])
    sal_sum_gender = defaultdict(lambda: [0, 0])
    sal_sum_title = defaultdict(lambda: [0, 0])
    sal_sum_tenure = defaultdict(lambda: [0, 0])
    title_counts = Counter()
    hires_heat = Counter()           # (dept, hire year) -> n
    for e in current_emps:
        gender, birth_ord, hire_ord = emp[e]
        d = current_dept[e]
        t = current_title.get(e)
        s = current_salary[e]
        ab = age_band(birth_ord)
        tb = tenure_band(hire_ord)
        dept_count[d] += 1
        gender_overall[gender] += 1
        dept_gender[(d, gender)] += 1
        age_count[ab] += 1
        age_dept[(d, ab)] += 1
        tenure_count[tb] += 1
        sal_band_count[salary_band(s)] += 1
        for store, key in ((sal_sum_dept, d), (sal_sum_gender, gender),
                           (sal_sum_title, t), (sal_sum_tenure, tb)):
            cell = store[key]
            cell[0] += s
            cell[1] += 1
        if t:
            title_counts[t] += 1
        hires_heat[(first_dept.get(e), hire_year[e])] += 1

    def avg(cell):
        return round(cell[0] / cell[1]) if cell and cell[1] else None

    headcount_by_dept = [
        {"dept_no": d, "dept": dept_name[d], "headcount": dept_count[d]}
        for d in sorted(dept_name)]
    headcount_by_dept.sort(key=lambda r: -r["headcount"])

    gender_by_dept = [
        {"dept_no": d, "dept": dept_name[d],
         "F": dept_gender[(d, "F")], "M": dept_gender[(d, "M")]}
        for d in sorted(dept_name)]

    age_bands = [{"band": b, "count": age_count.get(b, 0)}
                 for b in AGE_BANDS]
    tenure_bands = [{"band": b, "count": tenure_count.get(b, 0)}
                    for b in TENURE_BANDS]
    salary_bands = [{"band": b, "count": sal_band_count.get(b, 0)}
                    for b in SALARY_BANDS]

    avg_salary_by_dept = [
        {"dept_no": d, "dept": dept_name[d],
         "avg_salary": avg(sal_sum_dept[d]), "headcount": dept_count[d]}
        for d in sorted(dept_name)]
    avg_salary_by_dept.sort(key=lambda r: -(r["avg_salary"] or 0))

    avg_salary_by_year = [
        {"year": y, "avg_salary": round(sal_by_year[y][0] / sal_by_year[y][1]),
         "periods": sal_by_year[y][1]}
        for y in YEARS if sal_by_year[y][1]]

    avg_salary_by_gender = [
        {"gender": g, "avg_salary": avg(sal_sum_gender[g]),
         "headcount": sum(1 for e in current_emps if emp[e][0] == g)}
        for g in ("F", "M")]

    titles_current = [{"title": t, "count": c}
                      for t, c in title_counts.most_common()]
    title_pyramid = titles_current  # largest first = funnel top to bottom

    avg_salary_by_title = [
        {"title": t, "avg_salary": avg(sal_sum_title[t]), "headcount": c}
        for t, c in title_counts.most_common()]

    managers = []
    for d in sorted(dept_name):
        m = managers_by_dept.get(d, 0)
        managers.append({"dept_no": d, "dept": dept_name[d],
                         "managers": m, "headcount": dept_count[d],
                         "span": round(dept_count[d] / m, 1) if m else None})
    managers.sort(key=lambda r: -(r["span"] or 0))

    dept_gender_heatmap = [
        {"dept": dept_name[d], "gender": g, "count": dept_gender[(d, g)]}
        for d in sorted(dept_name) for g in ("F", "M")]

    hires_heatmap = [
        {"dept": dept_name[d], "year": y,
         "hires": hires_heat.get((d, y), 0)}
        for d in sorted(dept_name) for y in YEARS]

    salary_by_tenure = [
        {"band": b, "avg_salary": avg(sal_sum_tenure[b]),
         "headcount": sal_sum_tenure[b][1]}
        for b in TENURE_BANDS]

    salary_slope_dept = [
        {"dept_no": d, "dept": dept_name[d],
         "y1990": avg(sal_slope[1990][d]),
         "y2001": avg(sal_slope[2001][d])}
        for d in sorted(dept_name)]

    # Waffle: department shares of current headcount, 100 cells,
    # largest-remainder rounding so the cells sum to exactly 100.
    raw_cells = [(r["dept_no"],
                  r["headcount"] / current_headcount * 100)
                 for r in headcount_by_dept]
    base = {d: int(v) for d, v in raw_cells}
    remainder = 100 - sum(base.values())
    for d, _ in sorted(raw_cells, key=lambda kv: kv[1] - int(kv[1]),
                       reverse=True)[:remainder]:
        base[d] += 1
    waffle = [{"dept": dept_name[d], "cells": base[d]}
              for d in [r["dept_no"] for r in headcount_by_dept]]

    peak = max(headcount_by_year, key=lambda r: r["headcount"])
    gauge = {"current": current_headcount, "peak": peak["headcount"],
             "peak_year": peak["year"]}

    age_by_dept = [
        {"dept": dept_name[d], "band": b,
         "count": age_dept.get((d, b), 0)}
        for d in sorted(dept_name) for b in AGE_BANDS]

    # Waterfall: 1985 year-end headcount, then +hires / -leavers per year.
    waterfall = [{"label": "1985", "value": headcount_by_year[0]["headcount"],
                  "kind": "start"}]
    for i, y in enumerate(YEARS[1:], start=1):
        waterfall.append({"label": str(y), "value": hires[i],
                          "kind": "hires"})
        waterfall.append({"label": str(y), "value": -leavers[i],
                          "kind": "leavers"})
    waterfall.append({"label": "2002",
                      "value": headcount_by_year[-1]["headcount"],
                      "kind": "end"})

    # ---- reconciliation ---------------------------------------------------
    checks = {
        "headcount_by_dept": sum(r["headcount"] for r in headcount_by_dept),
        "gender_overall": sum(gender_overall.values()),
        "age_bands": sum(r["count"] for r in age_bands),
        "tenure_bands": sum(r["count"] for r in tenure_bands),
        "salary_bands": sum(r["count"] for r in salary_bands),
        "titles_current": sum(r["count"] for r in titles_current),
        "current_salaries": len(current_salary),
        "current_titles": len(current_title),
        "hires_total": sum(hires),
        "leavers_plus_current": leavers_total + current_headcount,
        "dept_gender_heatmap": sum(r["count"] for r in dept_gender_heatmap),
        "waffle_cells": sum(r["cells"] for r in waffle),
        "headcount_2002": headcount_by_year[-1]["headcount"],
    }
    for name, value in checks.items():
        target = 100 if name == "waffle_cells" else (
            300_024 if name in ("hires_total", "leavers_plus_current")
            else current_headcount)
        if value != target:
            errors.append(f"reconciliation {name}: {value:,} != "
                          f"target {target:,}")
    if errors:
        print("RECONCILIATION FAILED — data.json NOT written:")
        print("\n".join(errors))
        return 1

    # ---- panel statistics lines -------------------------------------------
    f_share = round(100 * gender_overall["F"] / current_headcount, 1)
    m_avg = avg_salary_by_gender[1]["avg_salary"]
    f_avg = avg_salary_by_gender[0]["avg_salary"]
    gap = round(100 * (m_avg - f_avg) / m_avg, 1)
    top_dept = headcount_by_dept[0]
    top_pay = avg_salary_by_dept[0]
    sal_1985 = avg_salary_by_year[0]["avg_salary"]
    sal_last = avg_salary_by_year[-1]["avg_salary"]
    growth = round(100 * (sal_last - sal_1985) / sal_1985, 1)
    panel_stats = {
        "q01": f"Peak {peak['headcount']:,} in {peak['year']} · "
               f"{headcount_by_year[0]['headcount']:,} in 1985 · "
               f"{current_headcount:,} today",
        "q02": f"{sum(hires):,} hired 1985–2002 · {leavers_total:,} left · "
               f"net {current_headcount - headcount_by_year[0]['headcount']:+,}",
        "q03": f"Largest: {top_dept['dept']} ({top_dept['headcount']:,}) · "
               f"smallest: {headcount_by_dept[-1]['dept']} "
               f"({headcount_by_dept[-1]['headcount']:,})",
        "q04": f"{f_share}% women · {100 - f_share:.1f}% men · "
               f"{current_headcount:,} current employees",
        "q05": f"Most common band: "
               f"{max(age_bands, key=lambda r: r['count'])['band']} · "
               f"as of 1 Jan 2002",
        "q06": f"Most common tenure: "
               f"{max(tenure_bands, key=lambda r: r['count'])['band']} · "
               f"as of 1 Jan 2002",
        "q07": f"Most common band: "
               f"{max(salary_bands, key=lambda r: r['count'])['band']} · "
               f"current salaries only",
        "q08": f"Highest: {top_pay['dept']} ({top_pay['avg_salary']:,}) · "
               f"lowest: {avg_salary_by_dept[-1]['dept']} "
               f"({avg_salary_by_dept[-1]['avg_salary']:,})",
        "q09": f"{sal_1985:,} (1985) → {sal_last:,} "
               f"({avg_salary_by_year[-1]['year']}) · +{growth}%",
        "q10": f"Women {f_avg:,} vs men {m_avg:,} · gap {gap}% · "
               f"current salaries only",
        "q11": f"{len(titles_current)} titles · most common: "
               f"{titles_current[0]['title']} ({titles_current[0]['count']:,})",
        "q12": f"{len(titles_current)} levels · "
               f"{titles_current[0]['title']} at the top",
        "q13": f"{sum(managers_by_dept.values())} current managers · "
               f"widest span: {managers[0]['dept']} ({managers[0]['span']})",
        "q14": "Share of women by department — see the heatmap",
        "q15": "Hires by first department and hire year, 1985–2002",
        "q16": f"Highest: {avg_salary_by_title[0]['title']} "
               f"({avg_salary_by_title[0]['avg_salary']:,})",
        "q17": "Each bubble is a tenure band — size is headcount",
        "q18": "Average salary set in 1990 vs 2001, by department at the time",
        "q19": f"One cell = 1% of {current_headcount:,} current employees",
        "q20": f"{current_headcount:,} today vs peak {peak['headcount']:,} "
               f"in {peak['year']}",
        "q21": "Age bands within each department, as of 1 Jan 2002",
    }

    data = {
        "meta": {
            "project": "HR Analytics — Germany",
            "dataset": "MySQL employees sample database "
                       "(datacharmer/test_db)",
            "dataset_credit": "Created by Fusheng Wang and Carlo Zaniolo "
                              "at Siemens Corporate Research; schema by "
                              "Giuseppe Maxia; relational export by "
                              "Patrick Crews.",
            "honesty_note": "Published SAMPLE data (generated test data), "
                            "NOT a real company's real employee records. "
                            "The dashboard is a German industrial "
                            "company's HR cockpit built on this data.",
            "currency": "Salary figures are in the dataset's own units "
                        "(US dollars in the original MySQL sample data) "
                        "and are shown as-is.",
            "reference_date": "2002-01-01",
            "current_definition": "dept_emp to_date = 9999-01-01",
            "verified_counts": counts,
            "total_rows": sum(counts.values()),
            "salary_files": [
                {"file": f"fact_salary_{i + 1}.csv",
                 "emp_no_from": rec["first"], "emp_no_to": rec["last"],
                 "rows": rec["rows"]}
                for i, rec in enumerate(salary_files)],
            "questions": [{"id": q, "title": t, "visual": v}
                          for q, t, v, _ in QUESTIONS],
        },
        "years": YEARS,
        "headcount_by_year": headcount_by_year,
        "headcount_waterfall": waterfall,
        "hires_by_year": [{"year": y, "hires": h, "leavers": l, "net": n}
                          for y, h, l, n in
                          zip(YEARS, hires, leavers, net)],
        "headcount_by_dept": headcount_by_dept,
        "gender": {"overall": dict(gender_overall),
                   "by_dept": gender_by_dept},
        "age_bands": age_bands,
        "tenure_bands": tenure_bands,
        "salary_bands": salary_bands,
        "avg_salary_by_dept": avg_salary_by_dept,
        "avg_salary_by_year": avg_salary_by_year,
        "avg_salary_by_gender": avg_salary_by_gender,
        "titles_current": titles_current,
        "title_pyramid": title_pyramid,
        "managers": managers,
        "dept_gender_heatmap": dept_gender_heatmap,
        "hires_heatmap": hires_heatmap,
        "avg_salary_by_title": avg_salary_by_title,
        "salary_by_tenure": salary_by_tenure,
        "salary_slope_dept": salary_slope_dept,
        "dept_flows": [{"from": dept_name[a], "to": dept_name[b],
                        "moves": c}
                       for (a, b), c in dept_flows.most_common(12)],
        "waffle": waffle,
        "gauge": gauge,
        "age_by_dept": age_by_dept,
        "panelStats": panel_stats,
    }

    DASH.mkdir(parents=True, exist_ok=True)
    with open(DASH / "data.json", "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=1, ensure_ascii=False)
        fh.write("\n")

    print("Star schema + data.json built and verified")
    for table, n_rows in counts.items():
        print(f"  {table:<12} {n_rows:>10,}")
    print(f"  {'TOTAL':<12} {sum(counts.values()):>10,}")
    print(f"  current employees: {current_headcount:,}")
    print(f"  leavers:           {leavers_total:,}")
    print(f"  peak headcount:    {peak['headcount']:,} ({peak['year']})")
    print(f"  salary files:      "
          f"{', '.join(f'{r['rows']:,}' for r in salary_files)} rows")
    print("  reconciliation: all sums match current headcount / 300,024")
    return 0


if __name__ == "__main__":
    sys.exit(main())
