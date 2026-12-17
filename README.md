# Multi-site workforce scheduling

**Every shift was covered, yet three part-time employees were each one shift short.** I built a Python scheduling model that gave all 60 employees their minimum hours and eliminated four hours of overtime in a two-week simulation.

[Excel roster](data/output/final_workforce_schedule_manager.xlsx) · [Power BI report](dashboards/workforce_scheduling_dashboard.pbix) · [Scheduling model](src/optimization_model.py)

## What full coverage missed

I tested two schedules against the same demand across four sites. The first filled positions one at a time. The second used Google OR-Tools to consider the full two weeks together.

![Power BI shows 452 assignments across four sites, 3,616 scheduled hours and zero overtime in the optimized roster.](docs/screenshots/06_powerbi_scheduling_overview.png)

*Figure 1. The optimized schedule fills 210 morning, 210 evening and 32 night assignments.*

## Results

| Two-week measure | First schedule | Optimized schedule |
| :--- | ---: | ---: |
| Assignments filled | 452 of 452 | 452 of 452 |
| Part-time staff meeting minimum hours | 16 of 19 | 19 of 19 |
| Full-time staff meeting minimum hours | 41 of 41 | 41 of 41 |
| Overtime | 4 hours | 0 hours |
| Estimated labour cost | $79,411.80 | $79,208.56 |

The [employee records](data/output/workload_comparison_by_employee.csv) show where the difference came from. Two retail associates and one warehouse associate each went from **32 to 40 hours**. With eight-hour shifts, five shifts are the fewest that meet the 38-hour target.

The $203.24 difference is a simulated cost comparison. The model prioritizes coverage and working hours, so another feasible roster could cost less.

## From a staffing plan to a shift

A supervisor can use the second page of the report to find a specific assignment. For example, the first row identifies the morning supervisor at Campus Facility Services on Monday, 3 August.

![Power BI shift explorer with filters for site, week, shift, role and employee. The first row shows a 7 a.m. supervisor start.](docs/screenshots/07_powerbi_schedule_operations.png)

*Figure 2. The same assignments feed the [printable weekly schedule](docs/screenshots/05a_printable_schedule_week1.png).*

## How I tested the model

An early version of the synthetic data had too few eligible shifts for some roles. I [compared demand with staff capacity](data/output/demand_capacity_role_audit.csv), revised the inputs and reran both schedules. The [walkthrough](docs/project-walkthrough.md) traces the staffing requirements through to the final roster.

I also solved a [separate public benchmark](benchmark_case_study/) with a different set of rules. An independent check of 1,344 activity intervals found **zero shortages and zero excesses**.

[Comparison data](data/output/kpi_comparison.csv) · [Mathematical formulation](reports/mathematical_formulation.md) · [Alternative schedules](data/output/scenario_analysis/scenario_summary.csv)

<details>
<summary><strong>Reproduce the optimized schedule</strong></summary>

From a fresh copy of the repository, use a Python virtual environment and the included [synthetic inputs](data/synthetic/).

```bash
python -m pip install -r requirements.txt
python src/optimization_model.py
```

This replaces the local `optimized_schedule.csv` and `optimized_kpis.csv` under `data/output/`. Check coverage, overtime and contract limits in [the saved KPIs](data/output/optimized_kpis.csv). Runtime and the exact assignment of equally suitable staff can vary. The separate benchmark has [its own instructions](benchmark_case_study/README.md).
</details>

[Ayman Azad · All projects](https://github.com/aymanazad600)
