# How the two-week roster was built

A shift needed a qualified employee at a specific site and time. Filling those positions was only half the problem. Each employee also needed enough work across the full fortnight.

[Results](../README.md#results) · [Model specification](../reports/mathematical_formulation.md) · [Source code](../src/optimization_model.py)

## Check the inputs

I started with [synthetic employees](../data/synthetic/employees.csv), their [availability](../data/synthetic/availability.csv) and [preferences](../data/synthetic/preferences.csv). A worker could be available for a shift and still lack the required role or skill.

![Employee records with role and contract information.](screenshots/02_raw_employee_data.png)

Next I compared demand by role against available labour. The first version left too few eligible shifts for some staff to reach their minimums. I revised the synthetic demand, then used the same [shift requirements](../data/synthetic/shifts.csv) for both scheduling methods.

![The shift demand table specifies staffing requirements across sites and dates.](screenshots/03_shift_demand.png)

[Capacity audit](../data/output/demand_capacity_role_audit.csv) · [Input design](../reports/dataset_design.md)

## Assign people to shifts

The [baseline](../src/baseline_scheduler.py) makes one assignment at a time. In the [CP-SAT model](../src/optimization_model.py), a binary decision represents whether a particular employee takes a shift. The solver enforces coverage, eligibility, working-hour limits and at most one shift per day.

Once the minimums are satisfied, the model gives priority to full-time hours and then minimizes overtime. It also accounts for preferences and how evenly work is distributed within contract groups.

![Individual employee assignments produced by the scheduling model.](screenshots/04_generated_schedule.png)

## Check the roster against the contracts

In the [employee comparison](../data/output/workload_comparison_by_employee.csv), look up `EMP_032`. The baseline assigned four shifts. The optimized roster assigned five, enough to meet the part-time target. The same change appears for `EMP_038` and `EMP_039`.

[Hours by employee](../data/output/contract_utilization_by_employee.csv) · [Contract summary](../data/output/contract_utilization_summary.csv) · [Scenario comparison](../data/output/scenario_analysis/scenario_summary.csv)

## Publish a weekly schedule

Each calendar cell gives the required headcount and the employees assigned to that site and shift. Highlighted overnight shifts end the next morning.

![First week of the all-sites calendar, with overnight shifts highlighted.](screenshots/05a_printable_schedule_week1.png)

[Week two](screenshots/05b_printable_schedule_week2.png) · [Manager workbook](../data/output/final_workforce_schedule_manager.xlsx) · [Individual rosters](../data/output/employee_rosters.xlsx) · [Site schedules](../data/output/site_schedules/) · [Power BI report](../dashboards/workforce_scheduling_dashboard.pbix)

## Reproduce the optimized schedule

Use a fresh copy of the repository and a Python virtual environment. Run these commands from the repository root.

```bash
python -m pip install -r requirements.txt
python src/optimization_model.py
```

This replaces `optimized_schedule.csv` and `optimized_kpis.csv` under `data/output/`. Compare the [saved measures](../data/output/optimized_kpis.csv) before and after running. Equally good schedules can assign different employees to a shift.

## Research and tools

I used web searches, AI tools and technical documentation for research, learning and troubleshooting. The [public benchmark](../benchmark_case_study/) documents its own sources and verification.
