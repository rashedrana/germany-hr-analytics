# Business Questions & Chart Problem-Solving
## HR Analytics Dashboard: 21 questions, 21 visual types

Dataset: MySQL "employees" sample database (`datacharmer/test_db`), created at
Siemens Corporate Research. Star schema in `../data/star/` (see
`model_diagram.md`): 300,024 employees, 9 departments, 331,603 department
assignments, 443,308 title periods, 2,844,047 salary periods, 3,919,015 rows
in total. All figures below are verified from `../data.json` (Stage 2 build,
reconciled in `build_star.py`).

**Reference date: 1 Jan 2002.** "Current" means an open assignment on that
date (`fact_dept_assignment.to_date = 9999-01-01`): 240,124 current employees.
59,900 of the 300,024 ever hired have left. Salary figures are in the
dataset's own units (US dollars in the original MySQL sample data) and are
shown as-is. Age and tenure bands are as of 1 Jan 2002.

**Honesty note:** this is the published SAMPLE database (generated test
data), not a real company's real employee records. The dashboard is a German
industrial company's HR cockpit built on this data; no number here is a real
employee's data.

---

**Q1. How has headcount changed over time?**
Visual: **Line chart** (headcount by year, 1985-2002).
Answer: 35,227 in 1985, rising every year to a peak of **266,209 in 1997**,
then falling to **240,124 in 2002**. The company grew for 12 years and has
shrunk for the last five.

**Q2. Hires vs leavers: is the workforce growing?**
Visual: **Waterfall chart** (1985 headcount, then +hires / -leavers per year,
ending at 2002 headcount).
Answer: **300,024 hired 1985-2002, 59,900 left, net +204,897** since 1985.
Hiring collapsed after 1997 (6,669 hires in 1997, 13 in 2000, none in
2001-2002) while leavers peaked at 7,610 in 2000. Since 1998 every year is
net negative.

**Q3. Which department is the largest today?**
Visual: **Bar chart** (current headcount by department, sorted descending).
Answer: **Development 61,386** (25.6% of the workforce), then Production
53,304 and Sales 37,701. Smallest is Finance at 12,437. Development alone
is almost five times Finance.

**Q4. What is the gender mix, overall and by department?**
Visual: **Donut chart** (overall) + department split in the same panel.
Answer: **40.0% women (96,010) and 60.0% men (144,114)** among current
employees. The mix is almost identical in every department (see Q14).

**Q5. How old is the workforce?**
Visual: **Bar chart** (current employees by 5-year age band, as of 1 Jan 2002).
Answer: Nobody is under 35 or over 49. **40-44 is the largest band
(92,376)**, then 45-49 (90,939) and 35-39 (56,809). The workforce is
concentrated in a 15-year age window, so a retirement wave is coming over
the next decade if hiring does not resume.

**Q6. How long do people stay? (tenure)**
Visual: **Bar chart** (current employees by tenure band, years since hire
date, as of 1 Jan 2002).
Answer: **10-14 years is the largest band (113,185)**, then 15+ years
(57,198) and 5-9 years (59,914). Only 1,207 people have under 3 years of
tenure, because almost no one was hired after 1999. Long tenure is the norm
here, not the exception.

**Q7. How are current salaries distributed?**
Visual: **Bar chart** (histogram, current salary per employee, 10k bands).
Answer: **60-70k is the most common band (56,236)**, then 70-80k (49,128)
and 50-60k (44,666). Only 85 people earn under 40k and 17,499 earn 100k or
more. The distribution is a smooth bell centred near 65k.

**Q8. Which department pays best on average?**
Visual: **Bar chart** (average current salary by department).
Answer: **Sales pays best at 88,853**, then Marketing (80,059) and Finance
(78,560). **Human Resources pays least at 63,922**, a gap of 24,931 (39%)
to Sales. Development, the largest department, sits mid-table at 67,658.

**Q9. How has the average salary grown since 1985?**
Visual: **Line chart** (average salary by year, all salary periods in that
year, 1985-2002).
Answer: **53,182 in 1985 to 72,684 in 2002, +36.7%** over 17 years, a
steady rise of roughly 1,000 per year with no flat or falling year. The
jump steepens after 1999 (66,525 to 72,684 in three years).

**Q10. Is there a gender pay gap?**
Visual: **Bar chart** (average current salary, women vs men).
Answer: Practically none. **Women 71,964 vs men 72,045, a gap of 81, or
0.1%.** The raw averages hide any department or title mix effect, but on
the headline number the pay gap is essentially zero.

**Q11. Which titles are most common today?**
Visual: **Treemap** (current employees by title, area = headcount).
Answer: Seven titles in total. **Senior Engineer is the largest (85,939)**,
then Senior Staff (82,024). Together the two senior titles hold 70.0% of
the workforce. Manager is the smallest tile: 9 people.

**Q12. What does the title pyramid look like?**
Visual: **Funnel chart** (titles ordered by seniority, widest at the top).
Answer: The pyramid is top-heavy, almost inverted. Senior Engineer
(85,939) and Senior Staff (82,024) dominate, Engineer (30,983) and Staff
(25,526) are far smaller, and Assistant Engineer (3,588) is the narrow
base. This is a senior workforce, not a pyramid with a wide junior base.

**Q13. How many managers per department, and their span of control?**
Visual: **Bar chart** (current managers per department, with span of
control as the value label).
Answer: **9 current managers, exactly one per department.** The span is
therefore the whole department: Development 61,386, Production 53,304,
down to Finance 12,437. In this dataset a "manager" is a single department
head, not a layer of team leads; the span numbers are a data quirk to read
with that in mind.

**Q14. Gender mix by department**
Visual: **Heatmap** (departments x gender, cell = headcount, colour =
women's share).
Answer: Women's share is almost flat everywhere: **Quality Management
highest at 40.4%, Marketing lowest at 39.5%**, all nine departments within
one percentage point of 40%. There is no department with a skewed gender
mix in this data.

**Q15. When was each department's workforce hired?**
Visual: **Heatmap** (departments x hire year, cell = hires).
Answer: Hiring was heavy in 1985-1987 in every department (Development
hired 7,845 in 1985 alone) and fades steadily to zero by 2000. Development
and Production dominate every year's hiring because they are the largest
departments. No department has a hiring bulge in a later year.

**Q16. What does each title pay on average?**
Visual: **Bar chart** (average current salary by title).
Answer: **Senior Staff pays most at 80,706**, ahead of Manager (77,724,
only 9 people) and Senior Engineer (70,823). **Assistant Engineer pays
least at 57,318.** The title premium from Assistant Engineer to Senior
Staff is 23,388 (41%).

**Q17. Does pay rise with tenure?**
Visual: **Bubble chart** (x = tenure band, y = average salary, bubble size
= headcount).
Answer: Yes, steadily. **1-2 years: 58,190; 3-4: 60,362; 5-9: 65,918;
10-14: 73,181; 15+ years: 78,130.** Pay rises 34.3% from the shortest to
the longest tenure band. The biggest bubble (10-14 years, 113,185 people)
is also near the top of the pay range.

**Q18. How did department pay grow, 1990 vs 2001?**
Visual: **Slope chart** (average salary 1990 vs 2001, one line per
department).
Answer: Every department rose. **Sales was highest in both years (74,929
to 87,511)** and Human Resources lowest in both (48,863 to 62,496), so no
department changed rank. **Customer Service grew fastest in both absolute
(+15,974) and percentage (+32.2%) terms**; Sales grew slowest in
percentage terms (+16.8%).

**Q19. Workforce composition at a glance**
Visual: **Waffle chart** (10 x 10 grid, 1 cell = 1% of the 240,124 current
employees, coloured by department).
Answer: Development 26 cells, Production 22, Sales 16, Customer Service 7,
Research 7, Marketing 6, Quality Management 6, Human Resources 5, Finance
5. Two departments hold almost half the workforce in 48 of the 100 cells.

**Q20. Headcount today vs the all-time peak**
Visual: **Gauge chart** (current headcount vs peak headcount).
Answer: **240,124 today vs a peak of 266,209 in 1997, 90.2% of peak.**
26,085 people (9.8%) have been lost since the peak, with no hiring to
replace them since 2000.

**Q21. Age structure by department**
Visual: **Small multiples** (one mini bar chart per department, same three
age bands).
Answer: The same three bands (35-39, 40-44, 45-49) appear in every
department, and 40-44 is the largest band in all nine. The age profile is
the same shape everywhere; no department is notably younger or older.

---

## Bonus panel (web edition only)

**Where do people move?** Top 12 department-to-department moves from
`fact_dept_assignment` (consecutive assignments of the same employee).
Development to Production is the largest flow (4,407 moves), then
Development to Research (4,328). Most moves run between the large
operational departments; Finance to Human Resources (904) is the smallest
flow in the top 12. Power BI users can reproduce it by self-joining
`fact_dept_assignment` on `emp_no` and counting consecutive assignments
(see `model_diagram.md`, design note on department moves).

---

Coverage checklist (Power BI visual palette): line ✓ · waterfall ✓ ·
bar ✓ · donut ✓ · treemap ✓ · funnel ✓ · heatmap ✓ · bubble ✓ ·
slope ✓ · waffle ✓ · gauge ✓ · small multiples ✓, plus KPI cards,
slicers, bookmarks and drill-through (layout spec). 21 questions, 12 visual
types. Every answer above is a number from `../data.json`, which was
reconciled against the raw dumps by `build_star.py` (exit 1 on any
mismatch).
