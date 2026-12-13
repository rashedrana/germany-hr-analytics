# HR Analytics: Germany

A Power BI-style HR dashboard for a German industrial company, built on the
MySQL "employees" sample database. Interactive web edition (Chart.js) plus a
Power BI package (star schema, DAX, layout spec).

**Live dashboard:** https://rashedrana.github.io/dashboards/hr-analytics/
**Data Model page:** https://rashedrana.github.io/dashboards/hr-analytics/model.html

## Dataset: read this first

Source: **MySQL Employees sample database** (`datacharmer/test_db` on GitHub:
https://github.com/datacharmer/test_db), also linked from the official MySQL
documentation. The data was originally created by Fusheng Wang and Carlo
Zaniolo at **Siemens Corporate Research** for database testing; Giuseppe Maxia
built the relational schema and Patrick Crews exported it to relational form.

**This is published SAMPLE data, not a real company's real employee records.**
The employees, salaries, titles and department histories are generated test
data. The dashboard is a German industrial company's HR cockpit built on this
data, the way HR reporting looks in a German company (headcount, tenure,
salary bands, department mix, gender share), but no number here is a real
employee's data. No licence file ships with the dataset; it is used here as
MySQL's published sample database, with attribution.

## Verified row counts

Counted from the dump files (`test_db-master/load_*.dump`, local only, never
committed). Rows are data tuples, not raw lines: see `prep.py` and the note
below on the salaries files.

| Table | Rows | Grain |
|---|---|---|
| employees | 300,024 | one row per employee |
| departments | 9 | one row per department |
| dept_emp | 331,603 | one row per employee-department assignment |
| dept_manager | 24 | one row per manager assignment |
| titles | 443,308 | one row per employee-title period |
| salaries | 2,844,047 | one row per employee-salary period |
| **Total** | **3,919,015** | |

Salary periods by file: `load_salaries1.dump` 967,330; `load_salaries2.dump`
946,986; `load_salaries3.dump` 929,731.

### The salaries 1-line difference

The three salary files sum to 2,844,048 *lines* (`wc -l`) but only 2,844,047
data rows, exactly the figure MySQL publishes. The extra line is a stray
blank line at the end of `load_salaries3.dump` (line 929,732, after the final
row `(499999,77303,'2001-11-29','9999-01-01');`). It contains no data and is
ignored by the parser. `prep.py` verifies this on every run.

## Scope

21 business questions, each with its own visual type (headcount trend,
department mix, tenure and age structure, salary bands and growth, title
pyramid, manager spans, gender share, hiring and leaving patterns, and more),
with a statistics line under every panel and a visible data-source panel,
the same series standard as the Energy, Industry, EV, Sales and Accident
Black Spots dashboards.

## Project layout

| Path | What it is |
|---|---|
| `prep.py` | Data inventory: reads the six dump tables, prints verified row counts, checks them against the published figures |
| `build_star.py` | Stage 2 ETL: builds the star schema + `dashboard/data.json`, verifies every count and reconciles every aggregate (exit 1 on any mismatch) |
| `data/star/` | Star-schema CSVs: `dim_employee` (300,024), `dim_department` (9), `dim_date` (6,574), `fact_dept_assignment` (331,603), `fact_dept_manager` (24), `fact_title` (443,308), `fact_salary_1..6` (2,844,047), 3,919,015 rows total |
| `dashboard/` | Web dashboard (`index.html`, `data.json`, `model.html`) and the Power BI package (`powerbi/`) |
| `sql/queries.sql` | 12 SQL queries on the star schema, tested against the CSVs |
| `DATA_DICTIONARY.md` | Data dictionary for every table and column |
| `README_DE.md` | German README |
| `notebooks/` | Key-numbers notebook reproducing the dashboard's headline figures |
| `outputs/` | Excel KPI workbook |
| `PIPELINE.md` | How the star schema is built from the raw dumps (Stage 2) |
| `test_db-master/` | Raw dataset (local only, gitignored, 168 MB) |

## Build

```bash
python3 prep.py   # verify the raw data against the published counts
```

```bash
python3 build_star.py  # rebuild the star schema + dashboard/data.json
```

The star schema, dashboard page, Power BI package, Data Model page,
queries.sql, key-numbers notebook, Excel KPI workbook, data dictionary
and German README are all in this repo.
