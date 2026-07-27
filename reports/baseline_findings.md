# Baseline Scheduler Findings

## Project

Benchmark-Inspired Multi-Site Workforce Scheduling Optimization System

---

## Purpose

This report documents the final operational greedy baseline used for comparison with the optimized CP-SAT schedule.

The baseline is designed to represent a reasonable manual or rule-based scheduling process. It is not intentionally weak, but it does not evaluate the entire two-week schedule globally.

---

## Baseline Method

The baseline scheduler:

1. processes the most constrained shifts first,
2. assigns only available employees,
3. checks role and skill eligibility,
4. allows at most one shift per employee per day,
5. respects weekly hour limits,
6. prevents invalid Night-to-next-Morning assignments,
7. prioritizes Full-Time employees below 64 hours,
8. then prioritizes Part-Time employees below 40 operational hours,
9. then moves Full-Time employees toward 80 hours,
10. uses workload, preference, skill count, wage, and employee ID as tie-breakers.

The baseline makes one local assignment decision at a time.

It does not reconsider earlier assignments after later scheduling problems become visible.

---

## Final Baseline Results

| KPI | Baseline Result |
|---|---:|
| Required assignments | 452 |
| Assigned positions | 452 |
| Coverage rate | 100% |
| Understaffed shifts | 0 |
| Labour cost | $79,411.80 |
| Overtime hours | 4 |
| Average preference score | 3.31 |
| Contract-group fairness score | 97.08 |
| Full-Time minimum success | 100% |
| Part-Time minimum success | 84.21% |
| Runtime | 1.6437 seconds |

---

## Workload Distribution

### Full-Time

| Measure | Result |
|---|---:|
| Employee count | 41 |
| Average hours | 70.24 |
| Median hours | 72 |
| Minimum hours | 64 |
| Maximum hours | 80 |
| Standard deviation | 4.15 |
| Employees meeting minimum | 41 |
| Minimum success rate | 100% |

### Part-Time

| Measure | Result |
|---|---:|
| Employee count | 19 |
| Average hours | 38.74 |
| Median hours | 40 |
| Minimum hours | 32 |
| Maximum hours | 40 |
| Standard deviation | 2.92 |
| Employees meeting minimum | 16 |
| Minimum success rate | 84.21% |

---

## Contract-Minimum Failures

Three Part-Time employees finished below the operational 40-hour minimum:

| Employee | Role | Baseline Hours | Required Minimum | Shortfall |
|---|---|---:|---:|---:|
| EMP_032 — Hayden Anderson | Retail Associate | 32 | 40 | 8 |
| EMP_039 — Riley Young | Retail Associate | 32 | 40 | 8 |
| EMP_038 — Emerson Young | Warehouse Associate | 32 | 40 | 8 |

The total Part-Time shortfall was:

```text
8 + 8 + 8 = 24 hours
```

At the same time, the baseline allocated 24 more hours to Full-Time employees than the optimized schedule:

```text
Baseline Full-Time total:   2,880 hours
Optimized Full-Time total:  2,856 hours
Difference:                    24 hours
```

This shows the limitation of local greedy decisions.

The baseline covered every shift, but it did not recognize early enough that those 24 hours were needed to protect three Part-Time minimums.

---

## Overtime Result

The baseline produced:

```text
4 overtime hours
```

The overtime occurred within the Part-Time schedule.

This happened even though a zero-overtime schedule existed.

The greedy scheduler could not globally rearrange assignments to avoid the overtime once earlier decisions had already been made.

---

## Why the Baseline Is Credible

The baseline should not be described as a deliberately poor schedule.

It:

- covers all staffing demand,
- respects operational eligibility,
- protects all Full-Time minimums,
- achieves most Part-Time minimums,
- produces a high fairness score,
- runs quickly,
- follows understandable business rules.

Its weakness is structural:

> It makes decisions locally instead of optimizing the entire planning horizon.

That makes it a fair comparison against the CP-SAT model.

---

## Baseline Interpretation

The baseline demonstrates that a reasonable rule-based scheduler can still miss important global outcomes.

It achieved:

- 100% coverage,
- zero understaffed shifts,
- complete Full-Time minimum compliance.

However, it also produced:

- 4 overtime hours,
- 3 Part-Time employees below minimum,
- higher labour cost,
- lower preference satisfaction,
- slightly lower workload fairness.

These are exactly the types of issues a mathematical optimization model is intended to solve.

---

## Final Conclusion

The operational greedy baseline is strong enough to be credible but limited enough to show the value of optimization.

It provides a realistic benchmark because it follows reasonable scheduling rules while still lacking global foresight.

The optimized schedule improves on this baseline by:

- maintaining 100% coverage,
- eliminating overtime,
- reducing cost,
- improving preferences,
- improving fairness,
- achieving 100% Part-Time minimum compliance.
