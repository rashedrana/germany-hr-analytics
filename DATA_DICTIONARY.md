# Data dictionary: HR Analytics (Germany)

Star schema built by `build_star.py` from the MySQL "employees" sample
database (`datacharmer/test_db`, created at Siemens Corporate Research).
Published sample data, not a real company's real employee records.
Reference date 1 Jan 2002. In every fact table, `to_date = 9999-01-01`
means the row is still open ("current"). Salary figures are in the
dataset's own units (US dollars in the original sample data).

Source tables hold 3,919,015 rows in total. The star schema adds the
generated DimDate (6,574 rows), so the seven model tables hold
3,925,589 rows. FactSalary ships as six CSV parts
(`fact_salary_1.csv` to `fact_salary_6.csv`, about 475,000 rows each)
that are appended into one table; part boundaries fall mid-employee.

## DimEmployee: `data/star/dim_employee.csv` (300,024 rows)

| Column | Type | Meaning |
|---|---|---|
| emp_no | integer, primary key | Employee number, 10001 to 499999 |
| first_name | text | First name, as published |
| last_name | text | Last name, as published |
| gender | text | M or F |
| birth_date | date | Date of birth |
| hire_date | date | Hire date, 1985 to 2000 in this data |

## DimDepartment: `data/star/dim_department.csv` (9 rows)

| Column | Type | Meaning |
|---|---|---|
| dept_no | text, primary key | Department code, d001 to d009 |
| dept_name | text | Marketing, Finance, Human Resources, Production, Development, Quality Management, Sales, Research, Customer Service |

## DimDate: `data/star/dim_date.csv` (6,574 rows, generated)

| Column | Type | Meaning |
|---|---|---|
| date | date, primary key | One row per day, 1985-01-01 to 2002-12-31 |
| year | integer | Calendar year |
| month | integer | Calendar month, 1 to 12 |
| quarter | integer | Calendar quarter, 1 to 4 |

## FactDeptAssignment: `data/star/fact_dept_assignment.csv` (331,603 rows)

One row per employee-department assignment period. 240,124 rows are
open (current employees). Department moves come from consecutive rows
for the same employee; the largest flow is Development to Production
with 4,407 moves.

| Column | Type | Meaning |
|---|---|---|
| emp_no | integer, foreign key | Employee |
| dept_no | text, foreign key | Department |
| from_date | date | Assignment start |
| to_date | date | Assignment end; 9999-01-01 means still in this department |

Quirks kept as published: 4 employees have a same-day department row
(an open row plus a zero-length row), and 21 employees have only a
zero-length row and count as leavers. Zero-length rows are ignored when
deciding status and department moves.

## FactDeptManager: `data/star/fact_dept_manager.csv` (24 rows)

One row per manager assignment since 1985; 9 rows are open, exactly one
current manager per department, so the span of control on the dashboard
equals the department headcount (a data quirk, not an org chart).

| Column | Type | Meaning |
|---|---|---|
| emp_no | integer, foreign key | Manager |
| dept_no | text, foreign key | Department managed |
| from_date | date | Appointment start |
| to_date | date | Appointment end; 9999-01-01 means current manager |

## FactTitle: `data/star/fact_title.csv` (443,308 rows)

One row per employee-title period; 240,124 rows are open. Seven titles:
Senior Engineer, Senior Staff, Engineer, Staff, Technique Leader,
Assistant Engineer, Manager.

| Column | Type | Meaning |
|---|---|---|
| emp_no | integer, foreign key | Employee |
| title | text | Job title during this period |
| from_date | date | Title start |
| to_date | date | Title end; 9999-01-01 means current title |

## FactSalary: `data/star/fact_salary_1.csv` to `fact_salary_6.csv` (2,844,047 rows)

One row per employee-salary period; 240,124 rows are open. Split into
six parts by row count, not by employee, because one CSV would be about
100 MB, over GitHub's file limit.

| Column | Type | Meaning |
|---|---|---|
| emp_no | integer, foreign key | Employee |
| salary | integer | Salary for this period, dataset's own units |
| from_date | date | Period start |
| to_date | date | Period end; 9999-01-01 means current salary |

Two salary averages exist and are never mixed on the dashboard: the
average of one current salary per employee is about 72,012; the average
of all salary periods starting in a year runs from 53,182 (1985) to
72,684 (2002).
