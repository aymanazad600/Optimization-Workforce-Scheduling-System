# Optimization Findings

## Project

Benchmark-Inspired Multi-Site Workforce Scheduling Optimization System

---

## Purpose

This report documents the final CP-SAT optimization model and its results.

The final model uses lexicographic optimization so that critical business rules are protected before lower-priority goals such as cost, preferences, and fairness are considered.

---

## Final Optimization Structure

The model solves the schedule in four stages.

### Stage 1 — Feasibility

The model first verifies that it can satisfy:

- exact staffing coverage,
- employee availability,
- role eligibility,
- required skills,
- one shift per employee per day,
- weekly hour limits,
- Night-to-next-Morning rest protection,
- Full-Time minimum of 64 hours,
- Part-Time operational minimum of 40 hours.

### Stage 2 — Full-Time-First Allocation

After all minimums are satisfied, the model maximizes total Full-Time hours toward 80 hours per employee.

### Stage 3 — Overtime Minimization

The model minimizes overtime without changing the results of Stages 1 and 2.

### Stage 4 — Business Quality

Among schedules that preserve the higher-priority decisions, the model improves:

- labour cost,
- employee preference satisfaction,
- skill use,
- workload fairness within role and contract groups.

---

## Final Model Size

| Measure | Result |
|---|---:|
| Employees | 60 |
| Sites | 4 |
| Planning horizon | 14 days |
| Shift rows | 126 |
| Required staffing assignments | 452 |
| Required staffing hours | 3,616 |
| Eligible assignment variables | 1,420 |
| Selected assignments | 452 |

---

## Solver Results

| Stage | Result |
|---|---|
| Contract feasibility | OPTIMAL |
| Full-Time-first allocation | OPTIMAL |
| Overtime minimization | OPTIMAL |
| Final business optimization | OPTIMAL |

The final solver runtime was:

```text
2.7513 seconds
```

---

## Final Optimized KPIs

| KPI | Optimized Result |
|---|---:|
| Labour cost | $79,208.56 |
| Overtime hours | 0 |
| Coverage rate | 100% |
| Understaffed shifts | 0 |
| Average preference score | 3.41 |
| Contract-group fairness score | 97.82 |
| Full-Time minimum success | 100% |
| Part-Time minimum success | 100% |
| Full-Time total hours | 2,856 |
| Part-Time total hours | 760 |

---

## Final Workload Distribution

### Full-Time

| Measure | Result |
|---|---:|
| Employee count | 41 |
| Average hours | 69.66 |
| Median hours | 72 |
| Minimum hours | 64 |
| Maximum hours | 80 |
| Standard deviation | 4.05 |
| Employees meeting minimum | 41 |
| Minimum success rate | 100% |

### Part-Time

| Measure | Result |
|---|---:|
| Employee count | 19 |
| Average hours | 40 |
| Median hours | 40 |
| Minimum hours | 40 |
| Maximum hours | 40 |
| Standard deviation | 0 |
| Employees meeting minimum | 19 |
| Minimum success rate | 100% |

---

## Contract-Policy Result

The final contract rule is:

```text
Full-Time minimum: 64 hours
Full-Time preferred target: 80 hours
Part-Time stated minimum: 38 hours
Part-Time operational minimum: 40 hours
```

The operational Part-Time value is 40 because all current shifts are 8 hours long.

The optimizer achieved:

```text
Every Full-Time employee: 64–80 hours
Every Part-Time employee: exactly 40 hours
```

This confirms complete contract compliance.

---

## Full-Time-First Allocation

After all minimums were satisfied, 232 hours remained:

```text
Total demand:              3,616 hours
Combined contract minimum: 3,384 hours
Remaining hours:             232 hours
```

The optimizer allocated those remaining hours toward Full-Time employees.

The final totals were:

```text
Full-Time: 2,856 hours
Part-Time:   760 hours
Total:     3,616 hours
```

---

## Baseline vs Optimized

| KPI | Baseline | Optimized | Change |
|---|---:|---:|---:|
| Labour cost | $79,411.80 | $79,208.56 | $203.24 lower |
| Overtime | 4 hours | 0 hours | 4 hours eliminated |
| Coverage | 100% | 100% | Maintained |
| Understaffed shifts | 0 | 0 | Maintained |
| Preference score | 3.31 | 3.41 | Improved |
| Fairness score | 97.08 | 97.82 | Improved |
| Full-Time minimum success | 100% | 100% | Maintained |
| Part-Time minimum success | 84.21% | 100% | Improved |

The cost reduction was:

```text
$203.24
```

The percentage reduction was approximately:

```text
0.26%
```

The cost saving is modest because both schedules cover the same 452 staffing assignments.

The stronger improvements are:

- zero overtime,
- complete Part-Time minimum compliance,
- better preference satisfaction,
- better fairness.

---

## Fairness Interpretation

The fairness score is calculated within comparable role and contract groups.

This avoids comparing Full-Time and Part-Time employees as if they should receive the same number of hours.

The optimized score was:

```text
97.82
```

The high value reflects:

- identical 40-hour Part-Time workloads,
- a narrow 64–80 hour Full-Time range,
- balanced allocation within role and contract groups.

---

## Scenario Stability

The final scenario analysis showed that all scenarios preserved:

- 100% coverage,
- zero overtime,
- complete Full-Time minimum compliance,
- complete Part-Time minimum compliance.

The cost range across scenarios was only:

```text
$62.48
```

This indicates that the optimized schedule is stable under different lower-priority management preferences.

---

## Business Value

The final optimizer provides value beyond cost reduction.

It:

- protects coverage,
- protects employee contract minimums,
- eliminates avoidable overtime,
- improves employee preferences,
- balances workloads,
- produces manager, site, and employee schedule outputs,
- creates a repeatable decision process.

---

## Final Conclusion

The final lexicographic CP-SAT model successfully solves the two-week multi-site workforce scheduling problem.

It achieved an optimal schedule with:

- 100% coverage,
- zero understaffing,
- zero overtime,
- complete Full-Time and Part-Time minimum compliance,
- lower labour cost,
- improved preference satisfaction,
- improved workload fairness.

The results demonstrate how mathematical optimization can improve a realistic workforce scheduling process while preserving clear business priorities.
