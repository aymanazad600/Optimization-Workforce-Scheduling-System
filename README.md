# Workforce scheduling

**At 3:45 p.m., one employee clocks out. Who takes over?** I built two Python models to solve different parts of the scheduling problem. The first assigns people to activities as demand changes throughout the day. The second distributes shifts across four sites so employees get enough hours over two weeks.

[The 15-minute roster](#the-15-minute-roster) · [The four-site schedule](#the-four-site-schedule) · [Results](#results) · [Mathematical formulation](#mathematical-formulation)

## The 15-minute roster

**Public benchmark · 10 employees · 7 days · 2 activities**

The [published scheduling problem](https://www.schedulingbenchmarks.org/matsp/index.php) gives a staffing requirement for each activity every 15 minutes. I had to decide when each employee would start and finish work, and which activity they would cover while on duty.

### One handoff, three people

On the first afternoon, both activities need one person. Employee 7 finishes at 3:45 p.m. Employee 8 takes over Activity 2, and Employee 1 starts work on Activity 1. Follow Employee 8 across the two columns.

![At 3:45 p.m. Employee 7 leaves Activity 2, Employee 8 switches from Activity 1 to 2 and Employee 1 starts Activity 1.](docs/screenshots/handoff.png)

If Employee 8 had stayed on Activity 1, there would still have been two people at work. Both would have been doing the same job.

### How the week held up

The model had to keep each person on an activity for at least an hour and leave at least 14 hours between shifts. In RosterViewer, each row represents one employee. Green and grey show the two activities. A change of colour within a shift marks a change of task.

![RosterViewer activity screen showing the first day’s shifts, including the switch between activities for Employee 8.](benchmark_case_study/docs/screenshots/optimal_roster_activities.png)

I checked the exported roster with a separate Python program. Seven days contain 672 quarter-hour intervals. Checking both activities gave **1,344 staffing checks**. All passed, with no shortages or excess staffing. The 10 employees worked **35 shifts totalling 302 hours**.

[Explore the benchmark and weekly roster](benchmark_case_study/) · [Read the independent checks](benchmark_case_study/data/output/benchmark_solution_optimal_0/verification_report.txt)

## The four-site schedule

**Synthetic data · 60 employees · 14 days · 4 sites**

The first schedule filled all 452 positions at a security tower, retail centre, warehouse and campus. Yet three part-time employees were each one shift short. I compared that first plan, built one assignment at a time, with a model that considered all 14 days together.

### What changed for one employee?

Hayden Anderson, a fictional retail associate, had four eight-hour shifts. That added up to 32 hours against a 38-hour target. The smallest workable schedule was five shifts, or 40 hours.

![Hayden worked August 8, 10, 11 and 12 in the first plan. The revised plan assigns August 8, 9, 13, 15 and 16.](docs/screenshots/hayden.png)

The model moved several shifts and kept Saturday evening on 8 August. Two other [part-time employees](data/output/workload_comparison_by_employee.csv) also went from four shifts to five.

## Results

Both plans used the same staffing requirements and **3,616 working hours**. The difference was how those hours were divided.

| Two-week simulation | First plan | Optimized plan |
| :--- | ---: | ---: |
| Positions filled | 452 of 452 | 452 of 452 |
| Part-time employees meeting their target | 16 of 19 | **19 of 19** |
| Full-time employees meeting their target | 41 of 41 | 41 of 41 |
| Overtime | 4 hours | **0 hours** |
| Estimated labour cost | $79,411.80 | $79,208.56 |

The revised plan cost **$203.24 less in the simulation**. That estimate compares these two rosters. The model gave coverage and working hours priority over cost.

### Excel roster · Who is on duty?

Find **Saturday, 8 August** in the calendar. In the Harbour Retail Center evening row, Hayden is one of six employees covering 3 p.m. to 11 p.m. The yellow rows mark overnight shifts.

![Excel weekly schedule showing staffing requirements and employee names by date, site and shift.](docs/screenshots/05a_printable_schedule_week1.png)

### Power BI · Where are the hours going?

The overview shows how staffing splits across sites and shifts. The retail centre has the largest number of assignments at 128. Across all sites, 32 assignments are overnight.

![Power BI overview showing all 452 assignments covered, 3,616 hours worked and no overtime.](docs/screenshots/06_powerbi_scheduling_overview.png)

The second page lets a supervisor filter by site, week, shift, role or employee. The first row shows Cameron Young starting at 7 a.m. at Campus Facility Services on Monday, 3 August.

![Power BI shift explorer with a filter bar, detailed assignments, daily counts and hours by role.](docs/screenshots/07_powerbi_schedule_operations.png)

### Scheduling model · How does a shift get filled?

For Hayden’s Saturday evening shift, the retail centre needs six associates. I first ruled out anyone unavailable or missing the required role or skill. The highlighted line tells the model to select exactly six eligible people for that shift.

![Python source from optimization_model.py, lines 294–311. The last line makes the number assigned equal the required headcount.](docs/screenshots/coverage-rule.png)

## Mathematical formulation

Both models use Google OR-Tools CP-SAT. The [activity model](reports/activity_roster_formulation.md) chooses shift boundaries and tasks. The [four-site model](reports/mathematical_formulation.md) assigns employees to predefined shifts and sets the order in which staffing goals are optimized.

<details>
<summary><strong>Project files and reproducibility</strong></summary>

- **Public benchmark** — [Problem instance](benchmark_case_study/data/raw/5_7_10_2.xml), [solver](benchmark_case_study/src/solve_benchmark.py), [verified solution](benchmark_case_study/data/output/benchmark_solution_optimal_0/) and [run instructions](benchmark_case_study/README.md).
- **Four-site simulation** — [Excel workbook](data/output/final_workforce_schedule_manager.xlsx), [Power BI file](dashboards/workforce_scheduling_dashboard.pbix), [Python model](src/optimization_model.py) and [comparison data](data/output/kpi_comparison.csv).
- **Further analysis** — [Input design and walkthrough](docs/project-walkthrough.md), [staffing capacity check](data/output/demand_capacity_role_audit.csv) and [alternative scenarios](data/output/scenario_analysis/scenario_summary.csv).

To reproduce the four-site schedule, use a fresh copy of this repository and a Python virtual environment.

```bash
python -m pip install -r requirements.txt
python src/optimization_model.py
```

This replaces `optimized_schedule.csv` and `optimized_kpis.csv` under `data/output/`. Compare the [saved measures](data/output/optimized_kpis.csv) before and after running. Equally good schedules can assign different employees to a shift.

</details>

[Ayman Azad · All projects](https://github.com/aymanazad600)
