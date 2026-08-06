# Optimization-Based Multi-Site Workforce Scheduling System

An end-to-end workforce scheduling project that transforms employee, site, availability, skill, contract, preference, and staffing-demand data into a validated two-week schedule using mathematical optimization.

The system produces operational outputs for managers, site supervisors, and employees.

![Project Workflow](docs/screenshots/01_project_workflow.png)

---

## 1. Business Problem

A multi-site service company must assign employees across security, retail, warehouse, and facility-service locations.

The schedule must:

- cover every required staffing position,
- assign only available and qualified employees,
- match required roles, skills, and certifications,
- prevent multiple assignments for the same employee on the same day,
- respect weekly and overtime limits,
- provide Full-Time employees at least 64 hours over two weeks,
- provide Part-Time employees at least 38 hours, operationalized as 40 hours because all shifts are 8 hours,
- improve employee preferences and workload fairness.

---

## 2. Project Scale

| Measure | Result |
|---|---:|
| Employees | 60 |
| Sites | 4 |
| Planning horizon | 14 days |
| Shift-demand rows | 126 |
| Required assignments | 452 |
| Required hours | 3,616 |
| Eligible assignment variables | 1,420 |

The project uses a synthetic dataset designed around realistic service-operation scheduling rules.

---

## 3. How the System Works

1. Load employee, site, availability, preference, and staffing-demand data.
2. Check employee eligibility for each shift.
3. Apply coverage, contract, role, skill, rest, and weekly-hour constraints.
4. Solve the schedule using Google OR-Tools CP-SAT.
5. Validate coverage, contract compliance, overtime, cost, preferences, and fairness.
6. Generate manager, employee, site, Excel, CSV, and Power BI outputs.

---

## 4. Optimization Method

The model uses binary assignment variables and four-stage lexicographic optimization:

1. Maximize feasible Full-Time hours.
2. Minimize overtime.
3. Improve employee preference satisfaction.
4. Improve workload fairness.

Higher-priority results are protected before lower-priority objectives are optimized.

The complete mathematical formulation is available in:

`reports/mathematical_formulation.md`

---

## 5. Final Results

| KPI | Greedy Baseline | Optimized Schedule |
|---|---:|---:|
| Coverage | 100% | 100% |
| Understaffed shifts | 0 | 0 |
| Labour cost | $79,411.80 | $79,208.56 |
| Overtime | 4 hours | 0 hours |
| Preference score | 3.31 | 3.41 |
| Fairness score | 97.08 | 97.82 |
| Full-Time minimum compliance | 100% | 100% |
| Part-Time minimum compliance | 84.21% | 100% |

**Solver status:** OPTIMAL

**Solver runtime:** approximately 2.75 seconds

The optimized schedule maintained complete coverage while eliminating overtime and achieving full contract compliance.

---

## 6. Problem Faced and Solution

An earlier synthetic dataset did not contain enough suitable staffing demand to provide all employees with the intended minimum hours.

A solver can optimize the available data, but it cannot repair unrealistic business inputs automatically.

The issue was resolved by:

- auditing staffing demand against employee contract capacity,
- checking demand by role and required skill,
- correcting the staffing-demand design,
- enforcing the final Full-Time and Part-Time minimum-hour rules,
- regenerating and validating the complete schedule.

The final model achieves:

- 100% coverage,
- 100% Full-Time minimum compliance,
- 100% Part-Time minimum compliance,
- zero overtime,
- zero contract violations.

---

## 7. Raw Data to Final Schedule

### Raw Employee Data

![Raw Employee Data](docs/screenshots/02_raw_employee_data.png)

### Staffing Demand

![Shift Demand](docs/screenshots/03_shift_demand.png)

### Generated Assignments

![Generated Schedule](docs/screenshots/04_generated_schedule.png)

### Printable Manager Schedule — Week 1

![Printable Schedule Week 1](docs/screenshots/05a_printable_schedule_week1.png)

### Printable Manager Schedule — Week 2

![Printable Schedule Week 2](docs/screenshots/05b_printable_schedule_week2.png)

---

## 8. Power BI Dashboard

The Power BI report contains two pages:

1. Scheduling Overview
2. Schedule Operations

The report supports interactive filtering by site, week, shift, role, and employee.

The Power BI file is included at:

`dashboards/workforce_scheduling_dashboard.pbix`

It can be opened using Power BI Desktop.

### Scheduling Overview

![Power BI Scheduling Overview](docs/screenshots/06_powerbi_scheduling_overview.png)

### Schedule Operations

![Power BI Schedule Operations](docs/screenshots/07_powerbi_schedule_operations.png)

---

## 9. Main Outputs

```text
data/output/
├── optimized_schedule.csv
├── optimized_kpis.csv
├── contract_utilization_by_employee.csv
├── final_workforce_schedule_manager.xlsx
├── employee_rosters.xlsx
├── workforce_scheduling_project_summary.xlsx
├── scenario_analysis/
└── site_schedules/
```

The consolidated summary workbook contains:

- Project Overview
- How the System Works
- Raw input data
- Generated Schedule
- Contract Validation

---

## 10. Project Structure

```text
Optimization-Workforce-Scheduling-System/
├── benchmark_case_study/
├── dashboards/
├── data/
│   ├── synthetic/
│   └── output/
├── docs/
│   └── screenshots/
├── reports/
├── src/
├── README.md
├── requirements.txt
└── .gitignore
```

---

## 11. Public Benchmark Case Study

A separate public Multi-Activity, Multi-Day Shift Scheduling benchmark instance was solved and verified to test the optimization approach against established scheduling rules.

### Benchmark instance

| Measure | Result |
|---|---:|
| Instance | 5_7_10_2 |
| Employees | 10 |
| Activities | 2 |
| Planning horizon | 7 days |
| Interval length | 15 minutes |
| Required hours | 302 |
| Generated shifts | 35 |

### Final benchmark result

| Metric | Result |
|---|---:|
| Solver status | OPTIMAL |
| Objective value | 0 |
| Coverage shortage | 0 |
| Coverage excess | 0 |
| Constraint violations | 0 |
| RosterViewer penalty | 0 |

![Verified Benchmark Roster](benchmark_case_study/docs/screenshots/optimal_roster_times.png)

The solution was checked using:

- automated parser and model tests,
- an independent verification script,
- RosterViewer,
- the benchmark verification guidance.

The benchmark administrator confirmed that a RosterViewer penalty of zero is valid when no constraint violations are displayed.

The benchmark is kept separate from the synthetic business model because it uses:

- 15-minute intervals,
- multiple activities,
- task switching inside shifts,
- different contract and coverage rules.

Full benchmark files, code, verification reports, screenshots, and results are available in:

`benchmark_case_study/`

## 12. Tools Used

- Python
- pandas
- NumPy
- Google OR-Tools CP-SAT
- openpyxl
- Excel
- Power BI
- Git and GitHub
- RosterViewer

---

## Project Status

The optimization model, validation, baseline comparison, scenario analysis, Excel outputs, Power BI dashboard, and GitHub presentation materials are complete.

## Resources Used

Web search, AI tools, and online documentation were used for research, learning, troubleshooting, and technical reference.

