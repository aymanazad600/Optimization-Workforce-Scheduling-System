# Dataset Design

## Purpose

This document defines the synthetic dataset structure for the Benchmark-Inspired Multi-Site Workforce Scheduling Optimization System.

The dataset is designed to represent a realistic workforce scheduling problem across multiple service sites. It includes employees, sites, shifts, availability, preferences, historical workload, and final schedule outputs.

The dataset must support both business analysis and mathematical optimization.

---

## Dataset Files

The project will use the following main files:

```text id="7bfp14"
data/synthetic/employees.csv
data/synthetic/sites.csv
data/synthetic/shifts.csv
data/synthetic/availability.csv
data/synthetic/preferences.csv
data/synthetic/historical_workload.csv
data/output/baseline_schedule.csv
data/output/optimized_schedule.csv
data/output/kpi_summary.csv
```

---

# 1. Employees Table

## File

```text id="hsm9t0"
data/synthetic/employees.csv
```

## Purpose

Stores employee-level information such as role, contract type, wage, skills, and weekly working limits.

## Columns

| Column               | Description                          |
| -------------------- | ------------------------------------ |
| employee_id          | Unique employee identifier           |
| employee_name        | Synthetic employee name              |
| contract_type        | Full-Time or Part-Time               |
| primary_role         | Main role of the employee            |
| skills               | List of skills/certifications        |
| base_hourly_rate     | Regular hourly wage                  |
| overtime_hourly_rate | Overtime hourly wage                 |
| min_weekly_hours     | Minimum preferred weekly hours       |
| max_weekly_hours     | Maximum allowed weekly hours         |
| max_overtime_hours   | Maximum overtime hours allowed       |
| seniority_level      | Junior, Intermediate, or Senior      |
| preferred_site_id    | Site the employee prefers to work at |

## Example Roles

* Security Guard
* Retail Associate
* Warehouse Associate
* Supervisor

## Example Skills

* Security License
* First Aid
* Cash Handling
* Forklift
* Inventory
* Supervisor

---

# 2. Sites Table

## File

```text id="s02gug"
data/synthetic/sites.csv
```

## Purpose

Stores information about company locations where employees may be assigned.

## Columns

| Column               | Description                              |
| -------------------- | ---------------------------------------- |
| site_id              | Unique site identifier                   |
| site_name            | Name of the site                         |
| site_type            | Security, Retail, Warehouse, or Facility |
| location             | Synthetic location                       |
| operating_hours      | General operating schedule               |
| risk_level           | Low, Medium, or High                     |
| weekend_demand_level | Low, Medium, or High                     |

## Example Site Types

* Security
* Retail
* Warehouse
* Facility

---

# 3. Shifts Table

## File

```text id="tfd9w1"
data/synthetic/shifts.csv
```

## Purpose

Stores all shifts that need staffing.

## Columns

| Column             | Description                          |
| ------------------ | ------------------------------------ |
| shift_id           | Unique shift identifier              |
| site_id            | Site where the shift occurs          |
| date               | Shift date                           |
| day_of_week        | Day name                             |
| shift_type         | Morning, Evening, or Night           |
| start_time         | Shift start time                     |
| end_time           | Shift end time                       |
| duration_hours     | Shift length                         |
| required_role      | Role required for the shift          |
| required_skill     | Skill required for the shift         |
| min_staff_required | Minimum number of employees required |
| demand_priority    | Normal, High, or Critical            |

## Example Shift Types

* Morning
* Evening
* Night

---

# 4. Availability Table

## File

```text id="bodmaa"
data/synthetic/availability.csv
```

## Purpose

Stores whether each employee is available for each shift.

## Columns

| Column              | Description                                      |
| ------------------- | ------------------------------------------------ |
| employee_id         | Employee identifier                              |
| shift_id            | Shift identifier                                 |
| is_available        | 1 if available, 0 if unavailable                 |
| availability_reason | Available, Requested Off, Sick, School, Personal |

## Optimization Use

This table creates the availability constraint:

An employee can only be assigned to a shift if they are available.

---

# 5. Preferences Table

## File

```text id="3de4hl"
data/synthetic/preferences.csv
```

## Purpose

Stores employee preference scores for shifts.

## Columns

| Column           | Description               |
| ---------------- | ------------------------- |
| employee_id      | Employee identifier       |
| shift_id         | Shift identifier          |
| preference_score | Score from 1 to 5         |
| preference_type  | Preferred, Neutral, Avoid |

## Optimization Use

This table supports soft constraints.

The optimizer can prefer assignments with higher preference scores when possible.

---

# 6. Historical Workload Table

## File

```text id="op2cos"
data/synthetic/historical_workload.csv
```

## Purpose

Stores previous workload information for fairness analysis.

## Columns

| Column                       | Description                        |
| ---------------------------- | ---------------------------------- |
| employee_id                  | Employee identifier                |
| previous_week_hours          | Hours worked in the previous week  |
| previous_week_night_shifts   | Number of night shifts last week   |
| previous_week_weekend_shifts | Number of weekend shifts last week |
| previous_week_overtime_hours | Overtime hours last week           |

## Optimization Use

This table helps measure fairness and workload balance.

---

# 7. Baseline Schedule Output

## File

```text id="naoo2h"
data/output/baseline_schedule.csv
```

## Purpose

Stores the simple non-optimized schedule.

## Columns

| Column          | Description                |
| --------------- | -------------------------- |
| shift_id        | Shift identifier           |
| employee_id     | Assigned employee          |
| site_id         | Site identifier            |
| date            | Shift date                 |
| shift_type      | Morning, Evening, or Night |
| assigned_hours  | Number of assigned hours   |
| assignment_cost | Labour cost of assignment  |
| schedule_type   | Baseline                   |

---

# 8. Optimized Schedule Output

## File

```text id="m6hbt1"
data/output/optimized_schedule.csv
```

## Purpose

Stores the optimized schedule created by the OR-Tools model.

## Columns

| Column          | Description                |
| --------------- | -------------------------- |
| shift_id        | Shift identifier           |
| employee_id     | Assigned employee          |
| site_id         | Site identifier            |
| date            | Shift date                 |
| shift_type      | Morning, Evening, or Night |
| assigned_hours  | Number of assigned hours   |
| assignment_cost | Labour cost of assignment  |
| schedule_type   | Optimized                  |

---

# 9. KPI Summary Output

## File

```text id="z0a0s7"
data/output/kpi_summary.csv
```

## Purpose

Stores business metrics used to compare the baseline and optimized schedules.

## Columns

| Column                   | Description                              |
| ------------------------ | ---------------------------------------- |
| schedule_type            | Baseline or Optimized                    |
| total_labor_cost         | Total labour cost                        |
| total_overtime_hours     | Total overtime hours                     |
| coverage_rate            | Percentage of required shifts covered    |
| understaffed_shifts      | Number of shifts below required coverage |
| average_preference_score | Average preference score of assignments  |
| fairness_score           | Workload balance metric                  |
| solver_runtime_seconds   | Solver runtime for optimized schedule    |

---

# Dataset Design Notes

The synthetic dataset should be realistic but controlled.

The first version will use:

| Item                | Planned Size |
| ------------------- | -----------: |
| Employees           |           60 |
| Sites               |            4 |
| Planning horizon    |      14 days |
| Shift types per day |            3 |
| Approximate shifts  |          168 |
| Main roles          |            4 |
| Main skills         |            6 |