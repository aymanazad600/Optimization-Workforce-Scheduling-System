# Exploratory Data Analysis Findings

## Purpose

This document summarizes the exploratory data analysis performed on the synthetic workforce scheduling dataset.

The purpose of this analysis is to understand the workforce structure, shift demand, availability patterns, employee preferences, and scheduling risks before building the baseline scheduler and optimization model.

---

## Dataset Summary

The synthetic dataset contains:

| Item                        | Count |
| --------------------------- | ----: |
| Employees                   |    60 |
| Sites                       |     4 |
| Shifts                      |   126 |
| Required staff assignments  |   214 |
| Availability records        | 7,560 |
| Preference records          | 7,560 |
| Historical workload records |    60 |

The dataset covers a 14-day planning horizon across four multi-site service operations:

* Downtown Security Tower
* Harbour Retail Center
* Northside Warehouse
* Campus Facility Services

---

## Workforce Composition

The employee pool contains four main roles:

| Role                | Employee Count |
| ------------------- | -------------: |
| Retail Associate    |             18 |
| Security Guard      |             18 |
| Warehouse Associate |             15 |
| Supervisor          |              9 |

This role distribution provides enough staffing capacity for the first version of the optimization model while still creating realistic scheduling pressure.

---

## Shift Demand

The dataset contains 126 shifts across the planning horizon.

The highest-demand site is:

| Site                    | Required Staff Assignments |
| ----------------------- | -------------------------: |
| Downtown Security Tower |                         74 |

This indicates that the security site is the largest operational pressure point in the scheduling problem.

The security site also includes night and weekend coverage requirements, making it more difficult to schedule than sites with only morning and evening operations.

---

## Availability Patterns

The lowest availability rate is for:

| Shift Type | Availability Rate |
| ---------- | ----------------: |
| Night      |            65.36% |

This means employees are less available for night shifts compared with morning or evening shifts.

This creates a realistic scheduling challenge because night shifts still require coverage, especially at the security site.

---

## Preference Patterns

The lowest average preference score is for:

| Shift Type | Average Preference Score |
| ---------- | -----------------------: |
| Night      |                     2.12 |

This shows that night shifts are not only harder to staff because of lower availability, but also less preferred by employees.

The optimization model should therefore avoid assigning too many night shifts to the same employees when possible.

---

## Skill Pressure

The highest skill pressure is:

| Skill            | Demand per Qualified Employee |
| ---------------- | ----------------------------: |
| Security License |                          4.11 |

This means security-licensed employees carry the highest relative demand pressure in the dataset.

This is important because the optimizer must satisfy skill constraints while also balancing workload and avoiding unfair distribution of difficult shifts.

---

## Main Scheduling Risks Identified

The EDA reveals several key scheduling risks:

1. **Security staffing pressure**
   Downtown Security Tower has the highest required staffing demand.

2. **Night shift difficulty**
   Night shifts have the lowest availability rate and lowest preference score.

3. **Skill bottleneck**
   Security License has the highest demand per qualified employee.

4. **Fairness risk**
   Without optimization, the same employees may receive too many night, weekend, or high-pressure shifts.

5. **Cost risk**
   If coverage is difficult, the company may rely on overtime or higher-cost employees.

---

## Why Optimization Is Needed

A simple manual or rule-based schedule may cover some shifts, but it is unlikely to minimize cost, balance workload fairly, and respect preferences at the same time.

The optimization model is needed to:

* satisfy shift coverage requirements,
* assign only available and qualified employees,
* reduce overtime,
* avoid unfair workload concentration,
* improve employee preference satisfaction,
* control labour cost,
* produce a measurable improvement over a baseline schedule.

---

## Conclusion

The EDA confirms that the synthetic dataset represents a realistic workforce scheduling problem.

The dataset includes enough complexity to justify mathematical optimization, especially because of high security-site demand, night-shift staffing difficulty, and skill-based assignment pressure.