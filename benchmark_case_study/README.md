# Scheduling two activities in 15-minute intervals

**A roster can have the right total hours and still leave a team short at 10 a.m.** I scheduled 10 employees across two activities and checked coverage every 15 minutes. The final roster matched demand in all 1,344 checks.

[Verified roster](data/output/benchmark_solution_optimal_0/employee_shifts.csv) · [Independent audit](data/output/benchmark_solution_optimal_0/verification_report.txt) · [Four-site scheduling project](../README.md#the-four-site-schedule)

## The scheduling problem

I used instance [5_7_10_2](data/raw/5_7_10_2.xml) from the public [Multi-Activity, Multi-Day Shift Scheduling Benchmark Instances](https://www.schedulingbenchmarks.org/matsp/index.php). Seven days give 672 quarter-hour intervals. Each one needs a separate staffing count for each activity.

For the illustration below, Activity 1 is the front desk and Activity 2 is the phone line. Alex, Jo and Kim stand for employees 8, 7 and 1. The names and duties are illustrative. The times come from the solved roster.

![The staffing handoff at 3:45 p.m.](../docs/screenshots/handoff.png)

![RosterViewer shows the opening hours of the seven-day benchmark.](docs/screenshots/optimal_roster_activities.png)

*Figure 1. A shift can include both activities. The [shift view](docs/screenshots/optimal_roster_times.png) shows when each employee starts and finishes.*

## Building the roster

The [mathematical formulation](../reports/activity_roster_formulation.md) describes the shift and activity decisions. I used [OR-Tools CP-SAT](src/solve_benchmark.py) to choose shift boundaries and assign one activity to each working interval. Each activity block must last at least an hour. Employees need at least 14 hours of rest between shifts and can start shifts on at most five consecutive days.

![The assigned workload for each of the ten employees compared with individual contract limits.](images/benchmark_results/employee_workload.png)

*Figure 2. Each employee’s total minutes fall within the limits in the [input file](docs/screenshots/benchmark_input_preview.png).*

## Results and verification

| Measure | Verified result |
| :--- | ---: |
| Shifts | 35 |
| Assigned hours | 302 |
| Quarter-hour assignments | 1,208 |
| Shortages / excesses | 0 / 0 |
| Shortest rest between shifts | 14 hours |
| Longest run of shift starts | 4 days |

The objective penalizes excess staffing and cannot be negative. The [solver](data/output/benchmark_solution_optimal_0/solver_summary.txt) returned zero with a best bound of zero, which proves optimality for this instance.

I then used a [separate Python check](src/verify_benchmark_solution.py) to reconstruct the schedule from the exported files. It checked workload limits, rest, duplicate assignments, activity continuity and coverage. RosterViewer also reported zero employee and coverage penalties for the [XML export](data/output/benchmark_solution_optimal_0/5_7_10_2.Solution.generated.xml).

[Coverage by interval](data/output/benchmark_solution_optimal_0/coverage_results.csv) · [Daily hours](images/benchmark_results/daily_assigned_hours.png) · [Demand by activity](images/benchmark_results/daily_demand_by_task.png)

<details>
<summary><strong>Reproduce the benchmark</strong></summary>

From the `benchmark_case_study` directory, use a Python 3.12 virtual environment and run the following commands in order.

```bash
python -m pip install -r requirements.txt
python -m pytest -q
python src/analyze_benchmark.py
python src/solve_benchmark.py
python src/verify_benchmark_solution.py
python src/export_benchmark_solution_xml.py
python src/generate_results_visualizations.py
```

The 14 tests check the parser and scheduling rules. New solutions go to `data/output/benchmark_solution/`. The [verified run](data/output/benchmark_solution_optimal_0/) is stored separately. Solver time and the exact roster can vary.

For RosterViewer, set the generated XML file’s `ProblemFile` element to the path of the corresponding local input file. Follow the benchmark’s [format and constraints](https://www.schedulingbenchmarks.org/matsp/instances1_225.html) and [verification guide](https://www.schedulingbenchmarks.org/matsp/verify.html).

</details>
