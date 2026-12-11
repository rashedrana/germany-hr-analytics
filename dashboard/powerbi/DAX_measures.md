# DAX Measures, HR Analytics (Power BI)

Model tables: `DimEmployee`, `DimDepartment`, `DimDate`,
`FactDeptAssignment`, `FactDeptManager`, `FactTitle`, `FactSalary`.
Create a dedicated measure table (`_Measures`) in Power BI and paste these
in one by one. Load the six `fact_salary_1..6.csv` files and append them in
Power Query into the single `FactSalary` table (2,844,047 rows).

Reference date: **1 Jan 2002**. "Current" in this model means an open
assignment on that date, i.e. `to_date = 9999-01-01`. All measures respond
to the Department, Gender and Focus Year slicers unless stated otherwise.

---

## Calculated columns (create these first)

In `DimEmployee` (age and tenure as of the reference date):

```dax
Age at 2002-01-01 =
DATEDIFF ( DimEmployee[birth_date], DATE ( 2002, 1, 1 ), YEAR )
```

```dax
Age Band =
VAR Age = DimEmployee[Age at 2002-01-01]
RETURN
    SWITCH (
        TRUE (),
        Age < 25, "<25",
        Age < 30, "25-29",
        Age < 35, "30-34",
        Age < 40, "35-39",
        Age < 45, "40-44",
        Age < 50, "45-49",
        Age < 55, "50-54",
        Age < 60, "55-59",
        "60+"
    )
```

```dax
Tenure Years =
DATEDIFF ( DimEmployee[hire_date], DATE ( 2002, 1, 1 ), YEAR )
```

```dax
Tenure Band =
VAR T = DimEmployee[Tenure Years]
RETURN
    SWITCH (
        TRUE (),
        T < 1, "<1 yr",
        T < 3, "1-2 yrs",
        T < 5, "3-4 yrs",
        T < 10, "5-9 yrs",
        T < 15, "10-14 yrs",
        "15+ yrs"
    )
```

In `FactDeptAssignment`, `FactTitle` and `FactSalary`:

```dax
Is Current =
IF ( 'FactDeptAssignment'[to_date] = DATE ( 9999, 1, 1 ), 1, 0 )
```
(Repeat the same column in `FactTitle` and `FactSalary`, each on its own
`to_date`.)

---

## Core headcount measures

```dax
Current Headcount =
CALCULATE (
    DISTINCTCOUNT ( FactDeptAssignment[emp_no] ),
    FactDeptAssignment[Is Current] = 1
)
```
(240,124 with no slicer filter.)

```dax
Total Employees Ever =
DISTINCTCOUNT ( DimEmployee[emp_no] )
```
(300,024.)

```dax
Leavers =
[Total Employees Ever] - [Current Headcount]
```
(59,900.)

```dax
Hires =
CALCULATE (
    DISTINCTCOUNT ( DimEmployee[emp_no] ),
    DimEmployee[hire_date] >= DATE ( 1985, 1, 1 )
)
```
Use with `DimDate[Year]` on the axis for hires per year. (300,024 hired
1985-2002; 35,316 in 1985, 13 in 2000, none in 2001-2002.)

```dax
Headcount Peak =
MAXX (
    VALUES ( DimDate[Year] ),
    [Current Headcount]
)
```
Note: this needs a headcount-by-year calculation (see "Headcount by year"
below); with the yearly table it returns 266,209 (1997).

```dax
Headcount vs Peak % =
DIVIDE ( [Current Headcount], 266209 ) * 100
```
(90.2% at the reference date. The 266,209 peak is a constant of this
dataset; if the data is refreshed, replace it with [Headcount Peak].)

## Headcount by year (for Q1, Q2, Q20)

Headcount in a year is not a simple row count: an employee counts in a year
if any of their department assignments covers 31 December of that year.
Build it as a calculated table in DAX, or in Power Query from
`FactDeptAssignment`:

```dax
Headcount by Year =
VAR Years =
    ADDCOLUMNS (
        VALUES ( DimDate[Year] ),
        "Headcount",
            CALCULATE (
                DISTINCTCOUNT ( FactDeptAssignment[emp_no] ),
                FactDeptAssignment[from_date] <= DATE ( DimDate[Year], 12, 31 ),
                FactDeptAssignment[to_date] > DATE ( DimDate[Year], 12, 31 )
            )
    )
RETURN
    Years
```
Expected results: 35,227 (1985) rising to 266,209 (1997), then 240,124
(2002). If the yearly values do not match, check the `to_date` filter:
open assignments carry `9999-01-01`.

Hires and leavers per year for the Q2 waterfall come from
`DimEmployee[hire_date]` (hires) and the last `to_date` of each leaver's
final assignment (leavers). Expected totals: 300,024 hires, 59,900 leavers.

## Gender measures (Q4, Q10, Q14)

```dax
Women Share % =
DIVIDE (
    CALCULATE ( [Current Headcount], DimEmployee[gender] = "F" ),
    [Current Headcount]
) * 100
```
(40.0% overall; 39.5% Marketing to 40.4% Quality Management by department.)

```dax
Men Share % =
100 - [Women Share %]
```

```dax
Avg Salary Women =
CALCULATE ( [Avg Current Salary], DimEmployee[gender] = "F" )
```
(71,964.)

```dax
Avg Salary Men =
CALCULATE ( [Avg Current Salary], DimEmployee[gender] = "M" )
```
(72,045.)

```dax
Gender Pay Gap % =
DIVIDE (
    [Avg Salary Men] - [Avg Salary Women],
    [Avg Salary Men]
) * 100
```
(0.1%.)

## Salary measures (Q7-Q9, Q16-Q18)

Average salary must use the *current* salary row per employee
(`FactSalary[Is Current] = 1`), not all 2,844,047 salary periods:

```dax
Avg Current Salary =
CALCULATE (
    AVERAGE ( FactSalary[salary] ),
    FactSalary[Is Current] = 1
)
```
(About 72,012 at the reference date across all current employees. Do not
confuse this with the 2002 figure of 72,684 in Q9: that one averages all
salary *periods* active in 2002, weighted by period, while this measure
averages one current salary row per employee. Both numbers are correct;
they answer different questions.)

```dax
Avg Salary 1985 =
CALCULATE (
    AVERAGE ( FactSalary[salary] ),
    DimDate[Year] = 1985
)
```

```dax
Salary Growth 1985-2002 % =
DIVIDE ( 72684 - 53182, 53182 ) * 100
```
(36.7%. This growth is on the *period* averages: 53,182 is the average of
all salary periods active in 1985 and 72,684 the same for 2002, the Q9
line chart. For a slicer-driven version, replace the constants with
`CALCULATE ( AVERAGE ( FactSalary[salary] ), DimDate[Year] = ... )` at each
anchor year. The Q9 line chart plots `AVERAGE ( FactSalary[salary] )` by
`DimDate[Year]` over all salary periods active in that year.)

```dax
Avg Salary by Title =
CALCULATE (
    [Avg Current Salary],
    FactTitle[Is Current] = 1
)
```
Use with `FactTitle[title]` on the axis. Expected: Senior Staff 80,706
(highest), Assistant Engineer 57,318 (lowest).

```dax
Salary 1990 =
CALCULATE (
    AVERAGE ( FactSalary[salary] ),
    DimDate[Year] = 1990
)
```

```dax
Salary 2001 =
CALCULATE (
    AVERAGE ( FactSalary[salary] ),
    DimDate[Year] = 2001
)
```
For the Q18 slope chart, plot both measures by department. Expected:
Sales 74,929 to 87,511; Human Resources 48,863 to 62,496.

## Title and manager measures (Q11-Q13)

```dax
Senior Titles Share % =
DIVIDE (
    CALCULATE (
        [Current Headcount],
        FactTitle[title] IN { "Senior Engineer", "Senior Staff" },
        FactTitle[Is Current] = 1
    ),
    [Current Headcount]
) * 100
```
(70.0%.)

```dax
Current Managers =
CALCULATE (
    DISTINCTCOUNT ( FactDeptManager[emp_no] ),
    FactDeptManager[Is Current] = 1
)
```
(9, one per department.)

```dax
Span of Control =
DIVIDE ( [Current Headcount], [Current Managers] )
```
(Per department: Development 61,386 down to Finance 12,437. Read with the
Q13 note: each department has a single manager row, so the span is the
whole department.)

## Display helpers

```dax
Selected Department =
SELECTEDVALUE ( DimDepartment[dept_name], "All departments" )
```

```dax
Selected Focus Year =
SELECTEDVALUE ( DimDate[Year], 2002 )
```

```dax
Reference Date Label =
"As of 1 Jan 2002 - current = open assignment (to_date 9999-01-01)"
```

---

Notes
- `FactSalary` has no single source file: append the six parts in Power
  Query (Append Queries) before building relationships. The parts split by
  row count, not by employee, so do not filter on `emp_no` ranges.
- Relationships are all single direction, dims to facts (see
  `model_diagram.md`). `DimDate` relates to `from_date` and `to_date` as
  inactive relationships; activate with `USERELATIONSHIP` where a visual
  needs a specific one.
- Salary figures are in the dataset's own units (US dollars in the original
  MySQL sample data); format them as whole numbers with a thousands
  separator, no currency conversion.
- KPI cards on Page 1 use: Current Headcount, Headcount vs Peak %, Women
  Share %, Avg Current Salary, Salary Growth 1985-2002 %, Leavers. Each
  card shows its value at the reference date.
