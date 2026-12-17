# Multi-site workforce scheduling

Can a manager cover every shift without leaving part-time staff short of hours? I built a Python scheduling model and tested it against a simpler scheduling rule using the same synthetic workforce.

**60 people · 4 sites · 14 days · 452 assignments**

[See a manager’s roster](docs/screenshots/05a_printable_schedule_week1.png) · [Inspect the solver](src/optimization_model.py) · [Open the benchmark](benchmark_case_study/)

![Power BI staffing overview for 60 employees, 452 assignments and 3,616 hours.](docs/screenshots/06_powerbi_scheduling_overview.png)

## Results

Both schedules covered every position. The difference was **who got the hours**. The baseline left three of 19 part-time employees below their minimum and used four hours of overtime. The optimized schedule met every minimum without overtime.

| Two-week comparison | Greedy baseline | Optimized |
| :--- | ---: | ---: |
| Demand covered | 100% | 100% |
| Part-time staff meeting minimum | 16 of 19 | 19 of 19 |
| Full-time staff meeting minimum | 41 of 41 | 41 of 41 |
| Overtime | 4 hours | 0 hours |
| Modelled labour cost | $79,411.80 | $79,208.56 |

The $203.24 difference is a result from this simulation. The model prioritizes hours and coverage, so the result does not establish a minimum possible cost or actual payroll savings.

[Compare metrics](data/output/kpi_comparison.csv) · [Check contract hours](data/output/contract_utilization_summary.csv) · [View the 452 assignments](data/output/optimized_schedule.csv)

## How the schedule works

I used Google OR-Tools CP-SAT to decide which eligible employee should fill each position. Availability, role, skills, hours and one assignment per day limit the choices. Each shift lasts eight hours, so reaching a 38-hour part-time minimum requires five shifts, or 40 hours.

The solver first maximizes full-time hours, then minimizes overtime. It then improves employee preferences and balances workload within contract groups while protecting higher-priority results.

**The hardest part was the input data.** An early version had too little eligible demand for some roles. I [audited demand against capacity](data/output/demand_capacity_role_audit.csv), revised the synthetic test case and reran the checks. A manager facing that gap in practice would need to review staffing levels or shift design.

## Inspect the output

- **For a manager** — [Week one](docs/screenshots/05a_printable_schedule_week1.png), [week two](docs/screenshots/05b_printable_schedule_week2.png) and the [Excel schedule](data/output/final_workforce_schedule_manager.xlsx).
- **For an analyst** — [Power BI overview](docs/screenshots/06_powerbi_scheduling_overview.png), [assignment explorer](docs/screenshots/07_powerbi_schedule_operations.png) and the [Power BI file](dashboards/workforce_scheduling_dashboard.pbix).
- **For a technical review** — [Mathematical model](reports/mathematical_formulation.md), [alternative scenarios](data/output/scenario_analysis/scenario_summary.csv) and the [original walkthrough](docs/project-walkthrough.md).

## Separate benchmark

I also solved a [seven-day public benchmark](benchmark_case_study/) with 10 employees and two activities. A separate verifier checked 1,344 coverage rows and reported zero shortage or excess intervals across 302 hours. This benchmark uses different rules from the four-site simulation.

[Read the verification report](benchmark_case_study/data/output/benchmark_solution_optimal_0/verification_report.txt) · [See the roster](benchmark_case_study/docs/screenshots/optimal_roster_times.png)

<details>
<summary><strong>Reproduce the optimized schedule</strong></summary>

From a fresh copy of the repository, use a Python virtual environment and the included [synthetic inputs](data/synthetic/).

```bash
python -m pip install -r requirements.txt
python src/optimization_model.py
```

This replaces the local `optimized_schedule.csv` and `optimized_kpis.csv` under `data/output/`. Check coverage, overtime and contract limits in [the saved KPIs](data/output/optimized_kpis.csv). Runtime and the exact assignment of equally suitable staff can vary. The separate benchmark has [its own instructions](benchmark_case_study/README.md).

</details>

[More projects by Ayman Azad](https://github.com/aymanazad600)
