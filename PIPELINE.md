# ETL Pipeline — HR Analytics (Stage 2)

How the star schema in `data/star/` and the dashboard aggregates in
`dashboard/data.json` are built from the raw MySQL sample-database dumps.
Everything is produced by one script, `build_star.py` (Python 3, standard
library only), which verifies every count before writing anything.

```bash
python3 build_star.py   # exit 0 = all counts match, all sums reconcile
python3 prep.py         # independent re-check of the raw dump counts
```

## Source

MySQL "employees" sample database (`datacharmer/test_db`), downloaded to
`test_db-master/` (local only, gitignored, 168 MB). Published sample data
— generated test data created at Siemens Corporate Research — **not** a
real company's real employee records. See the README for the full credit.

Raw files are MySQL `INSERT` dumps; every data tuple sits on its own line,
except the first tuple, which rides on the `INSERT` line (and except
`load_departments.dump` / `load_dept_manager.dump`, whose `VALUES` stands
alone on the header line). `build_star.py` parses tuples with the same
rules as `prep.py`.

## Star schema

| File | Rows | Grain | Source |
|---|---|---|---|
| `dim_employee.csv` | 300,024 | one row per employee | `load_employees.dump` |
| `dim_department.csv` | 9 | one row per department | `load_departments.dump` |
| `dim_date.csv` | 6,574 | one row per day, 1985-01-01 → 2002-12-31 | generated |
| `fact_dept_assignment.csv` | 331,603 | one row per employee–department assignment | `load_dept_emp.dump` |
| `fact_dept_manager.csv` | 24 | one row per manager assignment | `load_dept_manager.dump` |
| `fact_title.csv` | 443,308 | one row per employee–title period | `load_titles.dump` |
| `fact_salary_1..6.csv` | 2,844,047 | one row per employee–salary period | `load_salaries1..3.dump` |

**Total: 3,919,015 rows** — exactly the published figures.

### Why salaries are split into 6 files

`fact_salary` is ~100 MB as one CSV, over GitHub's 100 MB file limit and
far over the 25 MB web-upload limit. It is split into 6 parts of 475,000
rows each (~16–17 MB per file). The split is by row count, not by
`emp_no`: in this dataset `emp_no` correlates with hire date, so
`emp_no` ranges hold wildly uneven row counts (the first 65k employees
hold ~950k salary rows, one later 65k range only ~47k). Part boundaries
fall mid-employee; the `emp_no` range of each part is recorded in
`dashboard/data.json` → `meta.salary_files`. Load all six parts into one
Power BI table (same columns, same order).

### Relationships (for the Power BI model, Stage 4)

- `fact_dept_assignment[emp_no]` → `dim_employee[emp_no]`
- `fact_dept_assignment[dept_no]` → `dim_department[dept_no]`
- `fact_title[emp_no]` → `dim_employee[emp_no]`
- `fact_salary_*[emp_no]` → `dim_employee[emp_no]`
- `fact_dept_manager[emp_no]` → `dim_employee[emp_no]`,
  `fact_dept_manager[dept_no]` → `dim_department[dept_no]`
- Date fields join to `dim_date[date]` where a date grain is needed.

## Definitions used by the aggregates

- **Current employee** — has a `dept_emp` row with `to_date = 9999-01-01`
  (the dataset's open-ended marker). **240,124** employees. Cross-checked:
  exactly the same 240,124 employees have an open salary row and an open
  title row.
- **Leaver** — last `dept_emp` `to_date` is a real date; leave year is
  that date's year. **59,900** employees. 240,124 + 59,900 = 300,024.
- **Age / tenure bands** — as of **2002-01-01**, the last full year in the
  data (salary periods run into 2002).
- **Average salary in year Y** — mean of the salary levels whose period
  **starts** in year Y (a salary level set in Y), not a time-weighted mean.
- **Salary slope by department (1990 vs 2001)** — each salary period is
  assigned to the department the employee was in on the period's start
  date (joined via the `dept_emp` intervals).
- **Salary figures** — in the dataset's own units (US dollars in the
  original MySQL sample data), shown as-is.
- **Headcount by year** — employees hired on or before 31 Dec of the year
  and not left by then (exact recount per year, not hires-minus-leavers).

## Data quirks found (and handled)

1. **Salaries 1-line difference** (from Stage 1): the three salary files
   sum to 2,844,048 lines but 2,844,047 data rows — a stray blank line at
   the end of `load_salaries3.dump` (line 929,732). Ignored by the parser.
2. **4 employees with a same-day dept row** (91899, 228322, 469544,
   496147): two `dept_emp` rows share one `from_date` — an open-ended row
   plus a zero-length row (`from_date == to_date`). "Current" therefore
   means *any* row open-ended, not "the latest row is open-ended".
   Zero-length rows are ignored for status / first-department / flow
   logic but kept verbatim in the fact CSV.
3. **21 employees with only a zero-length dept row** (e.g. 14539,
   21086, 41818): a single one-day department assignment, then nothing.
   They keep that row and count as leavers in that row's year.
4. **No other anomalies**: every employee has exactly one open salary row
   iff they are current; department, title and salary open-row counts all
   agree at 240,124.

## Verification (all inside `build_star.py`, exit 1 on any failure)

- Every fact total equals the published count (employees 300,024;
  departments 9; dept_emp 331,603; dept_manager 24; titles 443,308;
  salaries 2,844,047).
- Reconciliation: headcount by department, by gender, by age band, by
  tenure band, by salary band and by current title all sum to the current
  headcount (240,124); hires (300,024) and leavers + current (59,900 +
  240,124) both equal the employee total; waffle cells sum to 100;
  headcount at end-2002 equals current headcount.
- Independent shell cross-checks (see the Stage 2 run log): `awk` counts
  of open `dept_emp` rows by department match `data.json` exactly;
  `grep` counts of open salary/title rows are 240,124 each.

## Dashboard aggregates (`dashboard/data.json`)

One key per business question (21 questions, `q01`–`q21`, listed in
`meta.questions` with their visual type), plus `panelStats` — the
statistics line shown under every dashboard panel. Headline figures:

| Figure | Value |
|---|---|
| Current employees | 240,124 |
| Leavers 1985–2002 | 59,900 |
| Peak headcount | 266,209 (1997) |
| Headcount 1985 → 2002 | 35,227 → 240,124 |
| Largest department | Development (61,386) |
| Women / men (current) | 96,010 / 144,114 (40.0% women) |
| Average salary 1985 → 2002 | 53,182 → 72,684 (+36.7%) |
| Gender pay gap (current avg) | women 71,964 vs men 72,045 (0.1%) |
| Most common title | Senior Engineer (85,939) |
| Current managers | 9 (one per department) |
