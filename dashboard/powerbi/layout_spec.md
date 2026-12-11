# Power BI Layout Spec, HR Analytics Dashboard

Design language follows modern end-to-end Power BI project style (cf. "The
Developer" YouTube channel's end-to-end dashboard projects): a clean canvas,
a slicer header, rounded KPI cards, bookmark-driven page navigation. The web
edition in `dashboard/index.html` is the visual reference, build the PBIX to
match it page for page.

## Global formatting
- Page size: 16:9 (1280 x 720)
- Background: #F6F7F9 · Cards: white, subtle shadow, rounded corners
- Accent: blue #1D4ED8 · Secondary teal #059669 · Dark text #1C2733 ·
  Muted text #68727E
- Font: Segoe UI (titles bold 14-16 pt, KPI values bold 20-24 pt, body
  10-11 pt)
- Department colors (use everywhere): Development #2563EB ·
  Production #0E7490 · Sales #059669 · Customer Service #D97706 ·
  Research #7C3AED · Marketing #DB2777 · Quality Management #65A30D ·
  Human Resources #EA580C · Finance #475569
- Gender colors: women #DB2777 · men #2563EB
- Title colors: Senior Engineer #1D4ED8 · Senior Staff #0E7490 ·
  Engineer #059669 · Staff #D97706 · Technique Leader #7C3AED ·
  Assistant Engineer #DB2777 · Manager #65A30D

## Data model (Get Data -> the CSVs in `../data/star/`)
Build on the **full dataset**: `dim_employee.csv` (300,024),
`dim_department.csv` (9), `dim_date.csv` (6,574),
`fact_dept_assignment.csv` (331,603), `fact_dept_manager.csv` (24),
`fact_title.csv` (443,308) and the six `fact_salary_1..6.csv` parts
appended in Power Query into one `FactSalary` table (2,844,047 rows).
Relationships (single direction, from dims to facts), see
`model_diagram.md`. Default the department slicer to All and the focus
year to 2002. Paste all measures from `DAX_measures.md` into a `_Measures`
table, and create the calculated columns listed there first (Age Band,
Tenure Band, Is Current).

## Slicer header (top band, synced to all pages)
- Department: dropdown slicer (DimDepartment[dept_name]), multi-select off,
  "All departments" default
- Gender: chiclet slicer (DimEmployee[gender]), F / M / All
- Focus year: slider slicer (DimDate[Year], 1985-2002) + a card showing
  [Selected Focus Year]; the headcount trend (Q1) and salary trend (Q9)
  respond to it, the "current" panels are fixed at 1 Jan 2002
- Reference-date card: "As of 1 Jan 2002 - current = open assignment
  (to_date 9999-01-01)"

## Page 1, Overview
KPI card row (6 cards):
1. Current Headcount (240,124) · 2. Headcount vs Peak % (90.2%) ·
3. Women Share % (40.0%) · 4. Avg Current Salary (about 72,012) ·
5. Salary Growth 1985-2002 % (+36.7%) · 6. Leavers (59,900)

Visuals:
- Main trend: line chart, Q1 headcount by year 1985-2002, peak 266,209 in
  1997 marked
- Waterfall: Q2 hires vs leavers bridge, 1985 headcount to 2002 headcount
- Bar: Q3 current headcount by department, department colors, sorted
  descending
- Donut: Q4 gender mix overall (40.0% women / 60.0% men)
- Gauge: Q20 current headcount vs peak (240,124 vs 266,209)
- Waffle: Q19 workforce composition, 10 x 10 grid, 1 cell = 1% of current
  employees (use a matrix of 100 shape visuals or a custom waffle visual;
  the web edition draws it with divs)

## Page 2, People: Age, Tenure, Titles
- Bar: Q5 age bands as of 1 Jan 2002 (only 35-39, 40-44, 45-49 populated)
- Bar: Q6 tenure bands as of 1 Jan 2002 (largest: 10-14 years, 113,185)
- Treemap: Q11 current employees by title (Senior Engineer largest,
  85,939)
- Funnel: Q12 title pyramid, senior titles at the top
- Small multiples: Q21 age bands within each department, one mini chart
  per department, same axis scale on all nine
- Bar: Q13 current managers per department with span of control as the
  data label (1 manager per department; span = department headcount)

## Page 3, Pay
- Bar (histogram): Q7 current salary distribution, 10k bands (peak:
  60-70k, 56,236)
- Bar: Q8 average current salary by department (Sales highest 88,853,
  Human Resources lowest 63,922)
- Line: Q9 average salary by year, 53,182 (1985) to 72,684 (2002)
- Bar: Q10 average current salary, women vs men (71,964 vs 72,045, gap
  0.1%)
- Bar: Q16 average current salary by title (Senior Staff highest 80,706,
  Assistant Engineer lowest 57,318)
- Bubble: Q17 average salary by tenure band, bubble size = headcount
  (pay rises 58,190 to 78,130 with tenure)
- Slope chart: Q18 average salary 1990 vs 2001 by department (Sales top
  both years; Customer Service steepest rise, +32.2%)

## Page 4, Structure & Movement
- Heatmap: Q14 gender mix by department (women's share 39.5%-40.4%, near
  flat; use a matrix with conditional color scales)
- Heatmap: Q15 hires by department and hire year, 1985-2002 (matrix with
  conditional color scales; hiring fades to zero by 2000)
- Bonus matrix: department-to-department moves (Development to Production
  4,407, the largest flow; see QUESTIONS.md bonus panel)
- Text box: how to read the manager spans (Q13 note) and the age/tenure
  reference date

## Page 5, About & Method
- Text box: what the dashboard answers, headline findings (peak headcount
  266,209 in 1997; hiring stopped after 2000; senior titles hold 70.0% of
  the workforce; gender pay gap 0.1%; Sales pays best, Human Resources
  least)
- Data source: MySQL "employees" sample database (datacharmer/test_db),
  created at Siemens Corporate Research; honesty note that this is
  published sample data, not a real company's real employee records
- Verified row counts table (300,024 / 9 / 331,603 / 24 / 443,308 /
  2,844,047 / total 3,919,015)
- Links (buttons with web URL actions): GitHub project, portfolio site
  dashboard page

## Navigation
Left vertical button bar on every page: Overview · People · Pay ·
Structure · About, page navigator or buttons with "Page navigation"
actions, selected page highlighted in the accent color.

## Publish checklist
- [ ] All slicers synced across pages 1-4
- [ ] Focus-year slicer tested (Q1/Q9 respond; "current" panels stay at
  1 Jan 2002)
- [ ] KPI cards checked against data.json headline numbers (240,124;
  90.2%; 40.0%; about 72,012; +36.7%; 59,900)
- [ ] Q5/Q6 bands show the 1 Jan 2002 reference date on the axis title
- [ ] Mobile layout: KPI cards 2 x 3, trend charts full width
- [ ] File saved as `HR_Analytics_Germany.pbix` next to this spec
