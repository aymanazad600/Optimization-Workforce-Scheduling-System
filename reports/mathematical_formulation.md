# Mathematical Formulation

## Project

Optimization-Based Multi-Site Workforce Scheduling System

---

## 1. Purpose

This document describes the final mathematical optimization model used to assign employees to shifts across multiple service sites over a two-week planning horizon.

The model is solved using Google OR-Tools CP-SAT.

The final version uses a **lexicographic optimization structure**. This means critical business rules are solved first and then fixed before lower-priority objectives are considered.

The model therefore does not allow a small cost saving or preference improvement to violate:

- staffing coverage,
- employee availability,
- role and skill eligibility,
- contract minimums,
- weekly limits,
- rest rules,
- Full-Time-first allocation,
- overtime minimization.

---

## 2. Business Problem

A multi-site service company must create a two-week employee schedule.

The company operates four different service locations:

- security,
- retail,
- warehouse,
- facility services.

Employees differ by:

- contract type,
- role,
- skills,
- availability,
- preference scores,
- wage rate,
- weekly hour limits,
- overtime limits.

Each shift requires:

- a specific site,
- a date,
- a shift type,
- a start time,
- an end time,
- a required role,
- a required skill,
- a required number of employees.

The scheduling system must cover every staffing position while producing a practical and fair schedule.

---

## 3. Final Planning Data

| Measure | Final Value |
|---|---:|
| Employees | 60 |
| Sites | 4 |
| Planning horizon | 14 days |
| Shift rows | 126 |
| Required staffing assignments | 452 |
| Required staffing hours | 3,616 |
| Eligible assignment variables | 1,420 |

---

## 4. Sets

Let:

| Symbol | Meaning |
|---|---|
| $E$ | Set of employees |
| $S$ | Set of shifts |
| $D$ | Set of dates |
| $W$ | Set of planning weeks |
| $R$ | Set of employee roles |
| $G$ | Set of role-contract groups |
| $S_d$ | Set of shifts occurring on date $d$ |
| $S_w$ | Set of shifts occurring during week $w$ |
| $E_g$ | Set of employees belonging to group $g$ |
| $I$ | Set of incompatible shift pairs |

A role-contract group contains employees with the same:

- primary role,
- contract type.

Examples include:

- Full-Time Security Guards,
- Part-Time Retail Associates,
- Full-Time Warehouse Associates.

---

## 5. Parameters

Let:

| Symbol | Meaning |
|---|---|
| $h_s$ | Duration in hours of shift $s$ |
| $q_s$ | Required number of employees for shift $s$ |
| $a_{e,s}$ | Availability indicator for employee $e$ and shift $s$ |
| $r_{e,s}$ | Role-eligibility indicator |
| $k_{e,s}$ | Skill-eligibility indicator |
| $p_{e,s}$ | Preference score for employee $e$ and shift $s$ |
| $c_e$ | Regular hourly wage of employee $e$ |
| $c^{OT}_e$ | Overtime hourly wage of employee $e$ |
| $H^{reg}_{e,w}$ | Regular weekly-hour limit |
| $H^{OT}_{e,w}$ | Maximum additional overtime hours |
| $L_e$ | Two-week minimum contract target |
| $U_e$ | Two-week preferred maximum used by the final model |
| $m_e$ | Number of listed skills for employee $e$ |

Eligibility is defined by:

```math
\text{eligible}_{e,s}
=
a_{e,s} \cdot r_{e,s} \cdot k_{e,s}
```

An assignment variable is created only when:

```math
\text{eligible}_{e,s}=1
```

---

## 6. Final Contract Targets

### Full-Time

```math
L_e = 64
```

```math
U_e = 80
```

Therefore, each Full-Time employee must receive:

```math
64 \le H_e \le 80
```

over the two-week planning horizon.

### Part-Time

The stated business minimum is:

```math
38 \text{ hours}
```

All current shifts are 8 hours long.

Therefore:

```math
4 \times 8 = 32 < 38
```

and:

```math
5 \times 8 = 40 \ge 38
```

The operational minimum becomes:

```math
L_e = 40
```

for Part-Time employees.

The final model requires:

```math
H_e \ge 40
```

for every Part-Time employee.

---

## 7. Decision Variables

### Assignment variable

```math
x_{e,s}
=
\begin{cases}
1, & \text{if employee } e \text{ is assigned to shift } s \\
0, & \text{otherwise}
\end{cases}
```

### Employee total-hours variable

```math
H_e = \sum_{s \in S} h_s x_{e,s}
```

### Weekly-hours expression

```math
H_{e,w}
=
\sum_{s \in S_w} h_s x_{e,s}
```

### Weekly overtime variable

```math
OT_{e,w} \ge 0
```

### Total overtime variable

```math
OT^{Total}
=
\sum_{e \in E}
\sum_{w \in W}
OT_{e,w}
```

### Group total-hours variable

For role-contract group $g$:

```math
T_g
=
\sum_{e \in E_g} H_e
```

---

## 8. Hard Constraints

## 8.1 Exact Staffing Coverage

Every shift must receive exactly its required number of employees:

```math
\sum_{e \in E} x_{e,s}
=
q_s
\qquad
\forall s \in S
```

Exact coverage prevents:

- understaffing,
- unnecessary overstaffing.

---

## 8.2 Availability

An unavailable employee cannot be assigned:

```math
x_{e,s}
\le
a_{e,s}
\qquad
\forall e \in E,\ s \in S
```

In implementation, no decision variable is created when:

```math
a_{e,s}=0
```

---

## 8.3 Role Eligibility

An employee must have the role required by the shift:

```math
x_{e,s}
\le
r_{e,s}
\qquad
\forall e \in E,\ s \in S
```

---

## 8.4 Skill Eligibility

An employee must possess the shift's required skill:

```math
x_{e,s}
\le
k_{e,s}
\qquad
\forall e \in E,\ s \in S
```

---

## 8.5 One Shift per Employee per Day

An employee cannot work more than one shift on the same calendar day:

```math
\sum_{s \in S_d} x_{e,s}
\le
1
\qquad
\forall e \in E,\ d \in D
```

---

## 8.6 Weekly Hour Limit

For each employee and week:

```math
H_{e,w}
\le
H^{reg}_{e,w}
+
H^{OT}_{e,w}
```

This prevents assignments beyond the employee's permitted weekly total.

---

## 8.7 Overtime Definition

Overtime is defined using:

```math
OT_{e,w}
\ge
H_{e,w}
-
H^{reg}_{e,w}
```

with:

```math
OT_{e,w} \ge 0
```

The solver minimizes overtime in Stage 3.

---

## 8.8 Night-to-Next-Morning Rest Rule

If a Night shift on one day and a Morning shift on the following day are incompatible, then:

```math
x_{e,s_1}
+
x_{e,s_2}
\le
1
```

for every employee $e$ and incompatible pair:

```math
(s_1,s_2) \in I
```

This prevents a Night shift followed immediately by the next day's Morning shift.

---

## 8.9 Full-Time Minimum

For every Full-Time employee:

```math
H_e \ge 64
```

---

## 8.10 Full-Time Preferred Maximum

For every Full-Time employee:

```math
H_e \le 80
```

In the final project, 80 hours acts as the maximum protected target for the two-week schedule.

---

## 8.11 Part-Time Operational Minimum

For every Part-Time employee:

```math
H_e \ge 40
```

This operationally satisfies the stated 38-hour target using five 8-hour shifts.

---

## 9. Lexicographic Optimization

The final model is not solved using one large weighted objective.

Instead, it is solved in four stages.

Each stage fixes its best result before the next stage begins.

---

## 9.1 Stage 1 — Feasibility

The first stage searches for any schedule satisfying all hard constraints.

Conceptually:

```math
\text{Find } x
```

subject to:

- exact coverage,
- eligibility,
- one shift per day,
- weekly limits,
- rest constraints,
- Full-Time minimum,
- Full-Time maximum,
- Part-Time minimum.

The final result was:

```text
OPTIMAL
```

This proves that the corrected demand design supports the final contract policy.

---

## 9.2 Stage 2 — Full-Time-First Allocation

After all contract minimums are guaranteed, the model maximizes total Full-Time hours:

```math
\max
\sum_{e \in E^{FT}} H_e
```

subject to all Stage 1 constraints.

The optimal result was:

```math
\sum_{e \in E^{FT}} H_e
=
2,856
```

This value is then fixed:

```math
\sum_{e \in E^{FT}} H_e
=
2,856
```

Role-contract group totals are also fixed so lower-priority objectives cannot transfer hours away from Full-Time employees later.

Part-Time employees collectively receive:

```math
19 \times 40 = 760
```

hours.

Therefore:

```math
2,856 + 760 = 3,616
```

which equals total demand.

---

## 9.3 Stage 3 — Overtime Minimization

With Full-Time-first allocation fixed, the model minimizes:

```math
\min OT^{Total}
```

where:

```math
OT^{Total}
=
\sum_{e \in E}
\sum_{w \in W}
OT_{e,w}
```

The final result was:

```math
OT^{Total}=0
```

This value is fixed before Stage 4.

---

## 9.4 Stage 4 — Business Quality Objective

After coverage, contract allocation, and overtime are fixed, the model minimizes a lower-priority business objective:

```math
\min
\left[
\text{LabourCost}
+
\lambda_P \text{PreferencePenalty}
+
\lambda_K \text{SkillGap}
+
\lambda_F \text{GroupFairnessDeviation}
\right]
```

### Labour cost

```math
\text{LabourCost}
=
\sum_{e \in E}
\sum_{s \in S}
c_e h_s x_{e,s}
+
\text{overtime premium}
```

### Preference penalty

Preference scores range from 1 to 5.

```math
\text{PreferencePenalty}_{e,s}
=
5-p_{e,s}
```

Total preference penalty:

```math
\sum_{e \in E}
\sum_{s \in S}
(5-p_{e,s})x_{e,s}
```

### Skill-gap penalty

Employees with more listed useful skills receive a smaller penalty.

Let:

```math
m^{max} = \max_{e \in E} m_e
```

Then:

```math
\text{SkillGap}_e
=
m^{max}-m_e
```

Total skill-gap penalty:

```math
\sum_{e \in E}
\sum_{s \in S}
(m^{max}-m_e)x_{e,s}
```

### Within-group fairness deviation

Fairness is measured inside each role-contract group.

For group $g$ with $n_g$ employees and fixed total $T_g$, the scaled deviation for employee $e \in E_g$ is:

```math
D_{e,g}
\ge
\left|
n_g H_e - T_g
\right|
```

The total fairness penalty is:

```math
\sum_{g \in G}
\sum_{e \in E_g}
D_{e,g}
```

This avoids comparing Full-Time and Part-Time employees as if they should have equal workloads.

---

## 10. Final Stage-4 Weights

The Balanced scenario uses:

| Weight | Value |
|---|---:|
| Preference penalty | 20 |
| Skill-gap penalty | 5 |
| Group-fairness penalty | 1 |

These weights affect only Stage 4.

They cannot change:

- coverage,
- contract minimums,
- Full-Time-first hours,
- minimum overtime.

---

## 11. Scenario Model

The scenario analysis changes only Stage-4 weights.

| Scenario | Preference Weight | Skill Weight | Fairness Weight |
|---|---:|---:|---:|
| Balanced | 20 | 5 | 1 |
| Cost Focused | 5 | 2 | 1 |
| Employee Friendly | 50 | 5 | 3 |
| Fairness Focused | 15 | 3 | 10 |

All scenarios preserve:

```math
\text{Coverage}=100\%
```

```math
OT^{Total}=0
```

```math
\text{FT minimum success}=100\%
```

```math
\text{PT minimum success}=100\%
```

---

## 12. Baseline Formulation

The comparison baseline is not a mathematical optimization model.

It is an operational greedy heuristic.

For each shift, it:

1. processes constrained shifts first,
2. identifies eligible employees,
3. removes employees violating daily, weekly, or rest rules,
4. ranks candidates using local priorities,
5. assigns the first required employees.

Its local priority order is:

1. Full-Time employee below 64 hours,
2. Part-Time employee below 40 hours,
3. Full-Time employee below 80 hours,
4. remaining eligible employees.

Tie-breakers include:

- current workload,
- weekly workload,
- preference,
- skill count,
- wage,
- employee ID.

The baseline cannot revise previous assignments globally.

---

## 13. Final Results

| KPI | Baseline | Optimized |
|---|---:|---:|
| Labour cost | $79,411.80 | $79,208.56 |
| Overtime | 4 hours | 0 hours |
| Coverage | 100% | 100% |
| Understaffed shifts | 0 | 0 |
| Preference score | 3.31 | 3.41 |
| Fairness score | 97.08 | 97.82 |
| Full-Time minimum success | 100% | 100% |
| Part-Time minimum success | 84.21% | 100% |

---

## 14. Final Optimized Workload

### Full-Time

```math
64 \le H_e \le 80
```

Observed:

| Measure | Value |
|---|---:|
| Average | 69.66 |
| Median | 72 |
| Minimum | 64 |
| Maximum | 80 |

### Part-Time

```math
H_e = 40
```

for every Part-Time employee.

Observed:

| Measure | Value |
|---|---:|
| Average | 40 |
| Median | 40 |
| Minimum | 40 |
| Maximum | 40 |

---

## 15. Why Lexicographic Optimization Was Chosen

A single weighted objective could allow an unexpected trade-off.

For example, a sufficiently large cost or preference improvement might compensate mathematically for missing a contract target.

The lexicographic structure prevents this.

The final priority relationship is:

```math
\text{Feasibility}
\succ
\text{Full-Time-first allocation}
\succ
\text{Overtime minimization}
\succ
\text{Cost, preference, skill, fairness}
```

The symbol:

```math
\succ
```

means “has higher priority than.”

This is the core mathematical design of the final project.

---

## 16. Model Scope and Limitation

The business model uses aggregated 8-hour shifts.

It does not currently represent:

- partial shifts,
- task switching inside a shift,
- 15-minute activity intervals,
- travel routing between sites,
- employee-requested shift swaps,
- uncertainty in demand,
- real-time rescheduling.

The separate MATSP benchmark study includes finer interval-based, multi-activity structures.

Those benchmark instances are not forced into the aggregated business model because they represent a different scheduling structure.

---

## 17. Final Conclusion

The final mathematical model is a lexicographic binary scheduling model implemented with CP-SAT.

It protects critical operational and contract rules before optimizing business quality.

The model produced an optimal two-week schedule with:

- 100% staffing coverage,
- zero understaffed shifts,
- zero overtime,
- complete Full-Time compliance,
- complete Part-Time compliance,
- lower labour cost,
- improved preference satisfaction,
- improved workload fairness.

The formulation demonstrates a practical application of:

- binary decision variables,
- constrained optimization,
- lexicographic objectives,
- linear expressions,
- absolute-deviation modeling,
- discrete scheduling,
- algorithmic comparison.
