-- HR Analytics: Germany, SQL analysis
-- Tables are the star-schema CSVs in data/star/ loaded with these names:
-- dim_employee, dim_department, dim_date, fact_dept_assignment,
-- fact_dept_manager, fact_title, and fact_salary (the six fact_salary_N.csv
-- parts appended into one table). Reference date 2002-01-01.
-- "Current" means to_date = '9999-01-01'. Salary figures are in the
-- dataset's own units. Source: MySQL employees sample database
-- (datacharmer/test_db), published sample data, not real employee records.

-- Q1. Verified row counts, reconciling to the published total 3,919,015
-- (dim_date is generated and excluded from the source total)
SELECT 'dim_employee' AS table_name, COUNT(*) AS rows_count FROM dim_employee
UNION ALL SELECT 'dim_department', COUNT(*) FROM dim_department
UNION ALL SELECT 'fact_dept_assignment', COUNT(*) FROM fact_dept_assignment
UNION ALL SELECT 'fact_dept_manager', COUNT(*) FROM fact_dept_manager
UNION ALL SELECT 'fact_title', COUNT(*) FROM fact_title
UNION ALL SELECT 'fact_salary', COUNT(*) FROM fact_salary;

-- Q2. Current headcount and leavers (240,124 current, 59,900 leavers)
SELECT COUNT(DISTINCT emp_no) AS current_employees
FROM fact_dept_assignment WHERE to_date = '9999-01-01';

-- Q3. Headcount by department today, largest first (Development 61,386)
SELECT d.dept_name, COUNT(*) AS headcount
FROM fact_dept_assignment a
JOIN dim_department d ON d.dept_no = a.dept_no
WHERE a.to_date = '9999-01-01'
GROUP BY d.dept_name
ORDER BY headcount DESC;

-- Q4. Gender mix of current employees (40.0% women)
SELECT e.gender, COUNT(*) AS headcount,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS share_pct
FROM fact_dept_assignment a
JOIN dim_employee e ON e.emp_no = a.emp_no
WHERE a.to_date = '9999-01-01'
GROUP BY e.gender;

-- Q5. Hires and leavers by year (hiring stops after 1999 in the sample data)
SELECT CAST(substr(hire_date, 1, 4) AS INTEGER) AS hire_year,
       COUNT(*) AS hires
FROM dim_employee
GROUP BY hire_year
ORDER BY hire_year;

-- Q6. Average salary of salary periods starting in each year
-- (53,182 in 1985 to 72,684 in 2002)
SELECT CAST(substr(from_date, 1, 4) AS INTEGER) AS start_year,
       COUNT(*) AS periods,
       ROUND(AVG(salary)) AS avg_salary
FROM fact_salary
GROUP BY start_year
ORDER BY start_year;

-- Q7. Average current salary by gender (gap 0.1%)
SELECT e.gender, COUNT(*) AS headcount, ROUND(AVG(s.salary)) AS avg_salary
FROM fact_salary s
JOIN dim_employee e ON e.emp_no = s.emp_no
WHERE s.to_date = '9999-01-01'
GROUP BY e.gender;

-- Q8. Average current salary by department (Sales highest, 88,853)
SELECT d.dept_name, COUNT(*) AS headcount, ROUND(AVG(s.salary)) AS avg_salary
FROM fact_salary s
JOIN fact_dept_assignment a
  ON a.emp_no = s.emp_no AND a.to_date = '9999-01-01'
JOIN dim_department d ON d.dept_no = a.dept_no
WHERE s.to_date = '9999-01-01'
GROUP BY d.dept_name
ORDER BY avg_salary DESC;

-- Q9. Current titles, most common first (Senior Engineer 85,939)
SELECT title, COUNT(*) AS headcount
FROM fact_title
WHERE to_date = '9999-01-01'
GROUP BY title
ORDER BY headcount DESC;

-- Q10. Average current salary by title (Senior Staff highest, 80,706)
SELECT t.title, COUNT(*) AS headcount, ROUND(AVG(s.salary)) AS avg_salary
FROM fact_title t
JOIN fact_salary s ON s.emp_no = t.emp_no AND s.to_date = '9999-01-01'
WHERE t.to_date = '9999-01-01'
GROUP BY t.title
ORDER BY avg_salary DESC;

-- Q11. Current managers per department (one per department, 9 in total)
SELECT d.dept_name, COUNT(*) AS current_managers
FROM fact_dept_manager m
JOIN dim_department d ON d.dept_no = m.dept_no
WHERE m.to_date = '9999-01-01'
GROUP BY d.dept_name
ORDER BY d.dept_name;

-- Q12. Largest department-to-department moves (Development to Production, 4,407;
-- zero-length assignment rows are ignored, as on the dashboard)
SELECT d1.dept_name AS from_dept, d2.dept_name AS to_dept, COUNT(*) AS moves
FROM fact_dept_assignment a1
JOIN fact_dept_assignment a2
  ON a2.emp_no = a1.emp_no AND a2.from_date = a1.to_date
 AND a2.dept_no <> a1.dept_no
JOIN dim_department d1 ON d1.dept_no = a1.dept_no
JOIN dim_department d2 ON d2.dept_no = a2.dept_no
WHERE a1.to_date <> '9999-01-01'
  AND a1.from_date < a1.to_date AND a2.from_date < a2.to_date
GROUP BY from_dept, to_dept
ORDER BY moves DESC
LIMIT 12;
