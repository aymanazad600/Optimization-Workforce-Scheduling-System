# Multi-Activity Workforce Scheduling — Public Benchmark Case Study

> A configurable OR-Tools CP-SAT scheduling framework adapted to a public multi-activity, multi-day benchmark and validated with a globally optimal zero-penalty result.

This case study extends the optimization approach used in the main [Multi-Site Workforce Scheduling System](https://www.schedulingbenchmarks.org/matsp/instances1_225.html). The purpose is to demonstrate that the scheduling framework is not tied to one synthetic dataset, business, or industry. Its constraints, input pipeline, objective, verification process, and outputs can be reconfigured for a different scheduling environment.

For public benchmark instance `5_7_10_2`, the model generated a schedule that:

- covers every required activity interval;
- assigns exactly the required `302` staff-hours;
- satisfies all employee workload and scheduling rules;
- creates `35` valid shifts across `10` employees;
- produces no understaffing or overstaffing;
- achieves an objective value of `0`;
- is proven globally optimal by OR-Tools CP-SAT;
- passes an independent Python audit; and
- displays a total penalty of `0` in RosterViewer.

---

## Why This Case Study Was Created

The main portfolio project solves a synthetic multi-site workforce scheduling problem with business rules such as site coverage, role eligibility, availability, contract hours, labour cost, preferences, overtime control, and workload fairness.

This benchmark introduces a different scheduling structure:

- multiple activities rather than multiple service sites;
- demand expressed in 15-minute intervals;
- activity changes within an employee's shift;
- permitted shift-start windows;
- minimum and maximum shift durations;
- employee-specific workload limits;
- minimum rest between shifts;
- maximum consecutive shift-start days; and
- minimum continuous activity-block lengths.

Adapting the framework to these rules provides external evidence that the optimization approach can be redesigned for another well-defined scheduling problem instead of only reproducing one fixed model.

> **Important distinction:** The main project is a multi-site, role-based workforce model. This public benchmark is a multi-activity, multi-day shift-scheduling problem. They are related through their configurable optimization architecture, but their business rules and results remain separate.

---

## Public Benchmark Source

The case study uses instance `5_7_10_2` from the public **Multi-Activity, Multi-Day Shift Scheduling Benchmark Instances** collection.

- [Benchmark instances and published results](https://www.schedulingbenchmarks.org/matsp/index.php)
- [Problem format and constraint guide](https://www.schedulingbenchmarks.org/matsp/instances1_225.html)
- [Documented solution-verification process](https://www.schedulingbenchmarks.org/matsp/verify.html)

The collection provides 225 instances in text and XML formats together with a problem definition, constraint documentation, and instructions for validating generated solution files in RosterViewer.

### Selected instance

| Property | Value |
|---|---:|
| Instance | `5_7_10_2` |
| Planning horizon | 7 days |
| Employees | 10 |
| Activities | 2 |
| Interval length | 15 minutes |
| Time intervals | 672 |
| Coverage records | 1,344 |
| Minimum required staff-hours | 302 |
| Maximum employee capacity | 380 hours |

---

## Project at a Glance

The workflow converts the public XML input into a validated optimization model, generates the employee schedule, exports the solution, and verifies it independently.

```mermaid
flowchart TD
    A["Public benchmark XML"] --> B["Parser and data checks"]
    B --> C["Configurable CP-SAT model"]
    C --> D["Optimal employee schedule"]
    D --> E["Independent Python audit"]
    D --> F["RosterViewer XML export"]
    F --> G["RosterViewer validation"]
```

---

## Project Visuals

<table>
  <tr>
    <td width="50%" align="center" valign="top">
      <a href="docs/screenshots/benchmark_input_preview.png">
        <img src="docs/screenshots/benchmark_input_preview.png" alt="Public benchmark XML input preview" width="100%">
      </a>
      <br>
      <sub><b>Public benchmark input.</b> Contract workload limits and 15-minute activity coverage requirements read from the XML instance.</sub>
    </td>
    <td width="50%" align="center" valign="top">
      <a href="docs/screenshots/cp_sat_model_excerpt.png">
        <img src="docs/screenshots/cp_sat_model_excerpt.png" alt="OR-Tools CP-SAT model excerpt" width="100%">
      </a>
      <br>
      <sub><b>Configurable Python model.</b> Employee workload rules and supporting solver logic implemented in OR-Tools CP-SAT.</sub>
    </td>
  </tr>
  <tr>
    <td width="50%" align="center" valign="top">
      <a href="docs/screenshots/optimal_roster_activities.png">
        <img src="docs/screenshots/optimal_roster_activities.png" alt="RosterViewer activity schedule with zero penalty" width="100%">
      </a>
      <br>
      <sub><b>Activity schedule.</b> The generated activity assignments are displayed in RosterViewer with a total penalty of zero.</sub>
    </td>
    <td width="50%" align="center" valign="top">
      <a href="docs/screenshots/optimal_roster_times.png">
        <img src="docs/screenshots/optimal_roster_times.png" alt="RosterViewer employee shift schedule" width="100%">
      </a>
      <br>
      <sub><b>Employee roster.</b> The final 35-shift schedule shows when each employee works across the seven-day horizon.</sub>
    </td>
  </tr>
</table>

---

## Configurable Constraint Design

The model is organized so that scheduling rules are read from the problem data and translated into CP-SAT constraints. The benchmark configuration includes:

| Constraint group | Model behaviour |
|---|---|
| Coverage | Meets the minimum staffing requirement for every activity and 15-minute interval |
| Activity assignment | Assigns exactly one activity during every worked interval |
| Shift boundaries | Prevents activity assignments outside an employee's shift |
| Shift length | Enforces minimum and maximum shift durations |
| Shift start | Allows starts only within permitted time ranges |
| Daily assignment | Allows at most one shift start per employee per calendar day |
| Rest | Maintains at least 14 hours between consecutive shifts |
| Consecutive days | Limits employees to no more than five consecutive shift-start days |
| Workload | Keeps every employee between their individual minimum and maximum total minutes |
| Activity continuity | Requires each continuous activity block to last at least 60 minutes |
| Objective | Minimizes the weighted quadratic penalty from staffing above preferred coverage |

This separation between data, constraints, and outputs is what makes the framework adaptable. A different implementation can retain the same workflow while adding, removing, or changing rules to match an organization's policies.

---

## Optimization Result

OR-Tools CP-SAT returned an objective value of `0` and a best bound of `0`. Because the penalty objective cannot be negative, this proves that no better result is possible for the implemented benchmark model.

| Metric | Final result |
|---|---:|
| Solver status | **OPTIMAL** |
| Objective value | **0** |
| Best bound | **0** |
| Optimality gap | **0** |
| Employees scheduled | 10 |
| Activities | 2 |
| Generated shifts | 35 |
| Activity assignments | 1,208 |
| Required hours | 302.0 |
| Assigned hours | 302.0 |
| Coverage shortage intervals | 0 |
| Coverage excess intervals | 0 |
| Total excess 15-minute assignments | 0 |
| Minimum observed rest | 840 minutes |
| Maximum consecutive shift-start days | 4 |
| Shortest continuous activity block | 60 minutes |
| Duplicate activity assignments | 0 |
| Independent verification | **PASS** |
| RosterViewer total penalty | **0** |
| Automated parser tests | **14 passed** |

The result is an exact-fit schedule: all required work is covered without adding unnecessary staffed intervals.

---

## Results Visualizations

### Employee workload compliance

![Employee workload compared with minimum and maximum limits](images/benchmark_results/employee_workload.png)

Each employee's assigned minutes remain within the workload range defined by their contract. The chart makes the employee-level feasibility checks visible rather than relying only on a solver status.

### Daily scheduled hours

![Daily assigned staff-hours](images/benchmark_results/daily_assigned_hours.png)

The final schedule assigns `302.0` staff-hours across the planning horizon. Hours in this chart are grouped by shift-start date, so work completed after midnight remains associated with the day on which the shift began.

### Demand by activity

![Daily minimum staffing demand by activity](images/benchmark_results/daily_demand_by_task.png)

This chart separates the daily staffing demand for Activity 1 and Activity 2. The final date appears because the benchmark horizon ends at 06:00 on January 8; it represents the final overnight portion of the seven-day scheduling horizon.

---

## Three-Layer Verification

Producing a solver result is not treated as sufficient evidence on its own. The project uses three complementary verification layers.

### 1. Parser and model tests

Fourteen automated tests validate important input assumptions, including:

- scheduling-horizon construction;
- 15-minute interval alignment;
- employee and contract parsing;
- coverage-row counts;
- shift-start rules;
- workload limits; and
- shared constraint values.

### 2. Independent solution audit

`verify_benchmark_solution.py` recalculates the schedule from the exported CSV files without relying on the solver's internal feasibility status. It checks:

- planning-horizon and interval alignment;
- permitted shift starts;
- shift-duration limits;
- daily shift-start limits;
- minimum rest;
- maximum consecutive days;
- employee workload limits;
- activity placement and continuity;
- interval-level coverage;
- duplicate assignments;
- the quadratic objective; and
- agreement among the exported files and solver summary.

The independent audit returned:

```text
Overall result: PASS
Coverage Shortage Intervals: 0
Coverage Excess Intervals: 0
Recalculated Objective: 0
Claimed Objective: 0
Errors: None
```

### 3. RosterViewer validation

The solution is converted to the benchmark's expected XML solution format and opened in RosterViewer using the documented verification workflow. The activity schedule, employee roster, and total penalty are then inspected visually.

RosterViewer displayed:

```text
Total penalty: 0
Employee penalty: 0
Coverage penalty: 0
```

This confirms that the exported schedule can be interpreted by the benchmark's external viewing and validation tool.

---

## Relationship to the Main Multi-Site Model

The two projects demonstrate the same broader capability from different directions.

| Main workforce project | Public benchmark case study |
|---|---|
| Synthetic business dataset | Publicly available benchmark instance |
| Multiple service sites | Multiple employee activities |
| Role and skill eligibility | Activity assignment and continuity |
| Availability and preferences | Permitted shifts and contract rules |
| Contract priorities and fairness | Employee-specific workload bounds |
| Labour cost and overtime objectives | Quadratic overstaffing penalty |
| Power BI operational dashboard | RosterViewer schedule validation |

The benchmark is not a replacement for the main business model. It is an additional validation exercise showing that the optimization workflow can be reconfigured for a substantially different constraint set and independently checked.

---

## Adapting the Framework for Client Requirements

Real scheduling projects rarely use identical policies. The framework can be configured for similar workforce and resource-allocation problems after the organization's rules, data quality, and operational priorities have been defined.

Possible extensions include:

| Client requirement | Example configuration |
|---|---|
| Locations and departments | Multiple sites, branches, units, production lines, or service areas |
| Roles and qualifications | Licences, certifications, skills, seniority, or equipment permissions |
| Staffing demand | Required headcount by date, shift, time interval, role, or activity |
| Employee availability | Time off, preferred hours, unavailable periods, and recurring patterns |
| Contract rules | Minimum hours, maximum hours, overtime thresholds, and employment categories |
| Labour regulations | Rest periods, break rules, consecutive-day limits, and night-work restrictions |
| Operational preferences | Preferred shifts, employee requests, continuity, and team composition |
| Cost control | Regular wages, overtime, premiums, agency labour, and understaffing penalties |
| Fairness | Balanced hours, weekend rotation, undesirable-shift distribution, and target workloads |
| Business priorities | Weighted or hierarchical objectives that reflect management decisions |
| Deliverables | CSV, Excel, database, dashboard, API, or scheduling-system exports |

A typical client implementation would follow this process:

1. document the operational rules and priorities;
2. inspect and validate the available data;
3. translate the rules into explicit constraints and objectives;
4. solve representative scheduling scenarios;
5. verify every critical rule independently;
6. review the schedule with operational users; and
7. deliver repeatable outputs with documentation.

The model is therefore best described as **adaptable to similar constraint-based scheduling problems**, not as a one-click solution for every scheduling environment.

---

## Reproducing the Case Study

### Requirements

- Python 3.12 or later
- OR-Tools
- pandas
- NumPy
- Matplotlib
- pytest

### 1. Create and activate a virtual environment

macOS or Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 2. Install dependencies

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 3. Run the automated tests

```bash
python -m pytest -q
```

Expected result:

```text
14 passed
```

### 4. Analyze the benchmark instance

```bash
python src/analyze_benchmark.py
```

### 5. Solve the scheduling problem

```bash
python src/solve_benchmark.py
```

The solver writes the current schedule and supporting CSV files to:

```text
data/output/benchmark_solution/
```

Solver runtimes can vary by computer and CP-SAT configuration. The preserved final output used in this case study is stored separately so that the verified portfolio result is not overwritten by an experimental run.

### 6. Verify the generated solution independently

```bash
python src/verify_benchmark_solution.py
```

Expected final checks:

```text
Overall result: PASS
Recalculated Objective: 0
Claimed Objective: 0
```

### 7. Export the RosterViewer solution

```bash
python src/export_benchmark_solution_xml.py
```

Open the exported solution XML in RosterViewer after setting its `ProblemFile` element to the local path of the matching benchmark problem file. The [benchmark verification guide](https://www.schedulingbenchmarks.org/matsp/verify.html) explains this process.

### 8. Generate the portfolio charts

```bash
python src/generate_results_visualizations.py
```

---

## Repository Structure

```text
benchmark_case_study/
├── README.md
├── requirements.txt
├── pytest.ini
├── src/
│   ├── __init__.py
│   ├── benchmark_parser.py
│   ├── analyze_benchmark.py
│   ├── solve_benchmark.py
│   ├── verify_benchmark_solution.py
│   ├── export_benchmark_solution_xml.py
│   └── generate_results_visualizations.py
├── tests/
│   └── test_benchmark_parser.py
├── data/
│   ├── raw/
│   │   ├── 5_7_10_2.xml
│   │   └── 5_7_10_2.ros
│   └── output/
│       ├── benchmark_analysis/
│       ├── benchmark_solution_optimal_0/
│       └── final_results/
├── images/
│   └── benchmark_results/
│       ├── employee_workload.png
│       ├── daily_assigned_hours.png
│       └── daily_demand_by_task.png
└── docs/
    ├── BenchmarkRules.pdf
    ├── ProblemDefinition.pdf
    ├── VerificationGuide.pdf
    └── screenshots/
        ├── benchmark_input_preview.png
        ├── cp_sat_model_excerpt.png
        ├── optimal_roster_activities.png
        └── optimal_roster_times.png
```

Temporary solver outputs, virtual environments, caches, and earlier experimental solutions are excluded from the public repository.

---

## Technologies Used

| Technology | Purpose |
|---|---|
| Python | Data processing, optimization workflow, exports, and verification |
| Google OR-Tools CP-SAT | Constraint programming and global optimality proof |
| pandas | Structured input and output validation |
| NumPy | Numerical processing |
| Matplotlib | Results visualizations |
| pytest | Automated parser and data tests |
| XML | Public benchmark input and RosterViewer solution exchange |
| RosterViewer | External schedule inspection and penalty validation |
| Git and GitHub | Version control, documentation, and portfolio presentation |

---

## Final Outcome

This case study demonstrates an end-to-end scheduling workflow:

- interpret a documented external problem;
- build a configurable constraint model;
- solve it to proven global optimality;
- independently recalculate every important result;
- export the schedule to an external format;
- validate it in RosterViewer; and
- communicate the result through clear tables, charts, and documentation.

The final schedule covers exactly `302` required staff-hours through `35` valid shifts and achieves a verified total penalty of `0`.
