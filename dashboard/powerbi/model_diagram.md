# Star Schema, HR Analytics (Power BI model)

```
              DimEmployee                    DimDepartment
             (emp_no PK)                     (dept_no PK)
      first_name, last_name,                   dept_name
      gender, birth_date,
      hire_date
          |        |        |
          +--------+--------+--------------+
          |                 |              |
  FactDeptAssignment  FactTitle     FactSalary
  (emp_no FK,         (emp_no FK,   (emp_no FK,
   dept_no FK,         title,        salary,
   from_date,          from_date,    from_date,
   to_date)            to_date)      to_date)
          |                                   |
          |              DimDate               |
          +----------- (date PK) --------------+
                       year, month, quarter
                               |
                       FactDeptManager
                       (emp_no FK,
                        dept_no FK,
                        from_date, to_date)
```

## Tables (CSVs in `../data/star/`)
| Table | Grain | Rows | Contents |
|---|---|---|---|
| DimEmployee | employee | 300,024 | emp_no, first/last name, gender, birth_date, hire_date |
| DimDepartment | department | 9 | dept_no, dept_name |
| DimDate | day | 6,574 | date, year, month, quarter (1985-01-01 to 2002-12-31) |
| FactDeptAssignment | employee-department assignment | 331,603 | emp_no, dept_no, from_date, to_date (9999-01-01 = open) |
| FactDeptManager | manager assignment | 24 | emp_no, dept_no, from_date, to_date (9 current) |
| FactTitle | employee-title period | 443,308 | emp_no, title, from_date, to_date (7 titles) |
| FactSalary | employee-salary period | 2,844,047 | emp_no, salary, from_date, to_date (6 CSV parts, appended) |

Total: 3,919,015 rows. Every count verified against the raw MySQL dumps
by `prep.py` and reconciled by `build_star.py`.

## Relationships (single direction, dims to facts)
- DimEmployee[emp_no] -> FactDeptAssignment[emp_no],
  FactDeptManager[emp_no], FactTitle[emp_no], FactSalary[emp_no]
- DimDepartment[dept_no] -> FactDeptAssignment[dept_no],
  FactDeptManager[dept_no]
- DimDate[date] -> FactDeptAssignment[from_date] and [to_date] (inactive),
  FactTitle[from_date] and [to_date] (inactive), FactSalary[from_date]
  and [to_date] (inactive), FactDeptManager[from_date] and [to_date]
  (inactive). Activate the needed one per visual with USERELATIONSHIP.
- Hide all key columns except the ones slicers need; mark DimDate[date]
  as the date table.

## Design notes
- **"Current" is a fact, not a filter on the employee table.** A current
  employee is one with an open department assignment
  (`FactDeptAssignment[to_date] = 9999-01-01`) at the 1 Jan 2002 reference
  date: 240,124 people. The same open-row rule gives the current title
  (240,124 open title rows) and the current salary (240,124 open salary
  rows); all three counts agree, which is the Stage 2 reconciliation
  check. Use the `Is Current` calculated column (see DAX_measures.md)
  rather than filtering `to_date` in every visual.
- **Two different salary averages exist, and both are used.** The average
  of one current salary row per employee is about 72,012 (Q8, Q10, Q16).
  The average of all salary periods active in a year is 53,182 in 1985
  rising to 72,684 in 2002 (Q9 line chart). They differ because the
  period average weights employees by how many salary periods they had
  in that year. Do not mix them in one visual.
- **Age and tenure are as of 1 Jan 2002**, computed in DAX from
  `birth_date` and `hire_date` (calculated columns in DAX_measures.md).
  Only the 35-39, 40-44 and 45-49 age bands are populated, and only
  1,207 current employees have under 3 years of tenure, because hiring
  effectively stopped after 1999.
- **Department moves** (bonus panel): consecutive rows of
  `FactDeptAssignment` for the same `emp_no`, ordered by `from_date`,
  give the move flows. Development to Production is the largest flow
  (4,407 moves). In Power Query, sort by `emp_no, from_date` and add an
  index column, then self-join on index + 1 within the same employee.
- **Manager spans are a data quirk, not an org chart.** Each department
  has exactly one current manager row, so the span of control equals the
  whole department (61,386 in Development). The dashboard says so on the
  panel (Q13).
- **Salary files split by row count, not by employee.** The six
  `fact_salary_*.csv` parts were cut at 475,000 rows each during Stage 2
  (emp_no correlates with hire date, so an emp_no split would have
  skewed the parts). Append all six in Power Query; never filter on the
  `emp_no` ranges in `data.json`.
- **Data quirks handled in Stage 2** (see PIPELINE.md): 4 employees have
  a same-day department row (an open row plus a zero-length row); 21
  employees have only a zero-length department row and are counted as
  leavers. One stray blank line at the end of the third raw salary dump
  is not a data row.
- Source data: MySQL "employees" sample database
  (`datacharmer/test_db`), created at Siemens Corporate Research.
  Published sample data, not a real company's real employee records.
