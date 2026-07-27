# Model Correction Findings

## Project

Benchmark-Inspired Multi-Site Workforce Scheduling Optimization System

---

## Purpose of This Report

This report explains why the original workforce demand model was revised and how the final scheduling model was corrected.

The first version of the synthetic dataset did not contain enough staffing demand to support the intended employee contract rules. As a result, the optimizer could not realistically assign the desired number of hours to all employees.

The final version corrects both the demand design and the scheduling priority structure.

---

## Original Modeling Problem

The earlier model used a two-week workforce dataset with:

- 60 employees,
- 4 service sites,
- 14 scheduling days,
- Morning, Evening, and Night shifts,
- role, skill, availability, preference, and wage information.

However, the original staffing demand was too low compared with the number of employees and the contract-hour targets.

This created an important modeling issue:

> The optimizer cannot assign hours that do not exist in the demand table.

The earlier schedule could satisfy coverage, but it could not also produce realistic full-time and part-time utilization because the total required work hours were too low.

---

## Final Contract Policy

The final business policy is:

1. Cover every required staffing position.
2. Give every Full-Time employee at least 64 hours over two weeks.
3. Give every Part-Time employee at least 38 hours over two weeks.
4. Because every current shift is 8 hours, the operational Part-Time minimum is 40 hours.
5. After all minimum targets are satisfied, allocate remaining work to Full-Time employees first, toward 80 hours.
6. Use employee availability, qualifications, skills, preference scores, workload balance, and labour cost when selecting between eligible employees.
7. Avoid overtime and invalid shift combinations.

### Why the Part-Time target becomes 40 hours

The stated Part-Time target is 38 hours over two weeks.

Current shifts are all 8 hours long:

- 4 shifts = 32 hours,
- 5 shifts = 40 hours.

Because 32 hours is below the stated target, the smallest feasible workload that satisfies the target is 40 hours.

Therefore:

> Part-Time stated minimum = 38 hours
> Part-Time operational minimum = 40 hours

---

## Final Demand Design

The staffing demand was redesigned so that contract minimums were feasible at both the company level and the role level.

The final demand pattern is:

| Site Type | Weekday Morning/Evening | Weekend Morning/Evening | Weekday Night | Weekend Night |
|---|---:|---:|---:|---:|
| Security | 3 | 4 | 2 | 3 |
| Retail | 4 | 6 | 0 | 0 |
| Warehouse | 5 | 3 | 0 | 0 |
| Facility Services | 3 | 2 | 0 | 0 |

This produced:

| Measure | Final Value |
|---|---:|
| Employees | 60 |
| Sites | 4 |
| Planning horizon | 14 days |
| Shift rows | 126 |
| Required staffing assignments | 452 |
| Required staffing hours | 3,616 |

---

## Company-Level Demand Audit

The workforce contains:

| Contract Type | Employee Count |
|---|---:|
| Full-Time | 41 |
| Part-Time | 19 |

The minimum contract-hour requirement is:

| Contract Requirement | Calculation | Hours |
|---|---:|---:|
| Full-Time minimum | 41 × 64 | 2,624 |
| Part-Time operational minimum | 19 × 40 | 760 |
| Combined minimum | 2,624 + 760 | 3,384 |

The final demand is 3,616 hours.

Therefore:

```text
Hours remaining after all minimums
= 3,616 - 3,384
= 232 hours
```

These 232 hours are available for moving Full-Time employees from 64 hours toward the preferred 80-hour target.

The demand audit passed.

---

## Role-Level Demand Audit

Demand was also checked separately by role because employees cannot automatically move between unrelated roles.

| Role | Required Hours | Combined FT/PT Minimum | Buffer |
|---|---:|---:|---:|
| Retail Associate | 1,024 | 984 | 40 |
| Security Guard | 992 | 960 | 32 |
| Supervisor | 608 | 552 | 56 |
| Warehouse Associate | 992 | 888 | 104 |

Every role has enough demand to satisfy both Full-Time and Part-Time minimum targets.

This is important because a company-level total alone could hide shortages inside individual roles.

---

## Final Optimization Structure

The original model relied more heavily on weighted penalties. The final model uses lexicographic optimization so that lower-priority goals cannot override critical business rules.

The final optimization stages are:

### Stage 1 — Feasibility

The model proves that it can satisfy:

- exact staffing coverage,
- employee availability,
- role and skill requirements,
- one shift per employee per day,
- weekly hour limits,
- night-to-next-morning rest rules,
- Full-Time minimum hours,
- Part-Time operational minimum hours.

### Stage 2 — Full-Time-First Allocation

After all minimums are protected, the model maximizes total Full-Time hours up to 80 hours per employee.

### Stage 3 — Overtime Minimization

The model minimizes total overtime without changing the higher-priority results.

### Stage 4 — Business Quality

Among schedules that preserve the earlier stages, the model improves:

- labour cost,
- preference satisfaction,
- skill use,
- workload fairness within comparable role and contract groups.

This structure is stronger than relying only on penalty weights because the protected rules cannot be sacrificed for a small cost or preference improvement.

---

## Final Optimized Result

The final CP-SAT model created:

| Measure | Final Result |
|---|---:|
| Eligible assignment variables | 1,420 |
| Selected assignments | 452 |
| Solver status | OPTIMAL |
| Coverage rate | 100% |
| Understaffed shifts | 0 |
| Labour cost | $79,208.56 |
| Overtime hours | 0 |
| Average preference score | 3.41 |
| Contract-group fairness score | 97.82 |
| Full-Time range | 64–80 hours |
| Part-Time range | 40–40 hours |

All 41 Full-Time employees met the minimum.

All 19 Part-Time employees met the operational minimum.

---

## Final Operational Greedy Baseline

The final baseline is not an intentionally weak first-ID scheduler.

It is a reasonable operational greedy heuristic that:

- processes difficult shifts first,
- checks availability, role, and skill,
- enforces one shift per day,
- respects weekly limits and rest rules,
- prioritizes Full-Time employees below 64 hours,
- then Part-Time employees below 40 hours,
- then Full-Time employees toward 80 hours,
- uses workload, preference, skills, wage, and employee ID as tie-breakers.

The baseline still makes one assignment decision at a time. It does not optimize the complete two-week schedule globally.

Its final result was:

| Measure | Baseline Result |
|---|---:|
| Coverage rate | 100% |
| Understaffed shifts | 0 |
| Labour cost | $79,411.80 |
| Overtime hours | 4 |
| Average preference score | 3.31 |
| Contract-group fairness score | 97.08 |
| Full-Time minimum success | 100% |
| Part-Time minimum success | 84.21% |

Three Part-Time employees ended at 32 hours instead of 40 hours:

- two Retail Associates,
- one Warehouse Associate.

The baseline covered every shift, but local decisions allocated 24 hours to Full-Time employees that were needed by those three Part-Time employees.

---

## Baseline vs Optimized Comparison

| KPI | Baseline | Optimized | Improvement |
|---|---:|---:|---:|
| Labour cost | $79,411.80 | $79,208.56 | $203.24 lower |
| Overtime | 4 hours | 0 hours | 4 hours eliminated |
| Coverage | 100% | 100% | Maintained |
| Understaffed shifts | 0 | 0 | Maintained |
| Preference score | 3.31 | 3.41 | Improved |
| Fairness score | 97.08 | 97.82 | Improved |
| Full-Time minimum success | 100% | 100% | Maintained |
| Part-Time minimum success | 84.21% | 100% | Improved |

The optimized model improved the schedule without exaggerating the financial result.

The main value is:

- complete contract compliance,
- zero overtime,
- lower cost,
- better preference satisfaction,
- better workload balance,
- full coverage.

---

## Main Modeling Lesson

The most important lesson from this correction is that optimization quality depends on model design before the solver is run.

A solver cannot fix unrealistic input demand.

The final process required:

1. defining the contract policy clearly,
2. calculating minimum workforce-hour requirements,
3. checking demand by role,
4. redesigning staffing demand,
5. validating feasibility,
6. protecting business priorities lexicographically,
7. comparing the optimizer against a credible baseline.

This made the final project more realistic, mathematically defensible, and suitable for business use.

---

## Final Conclusion

The corrected model now represents a realistic two-week multi-site workforce scheduling problem.

It demonstrates that mathematical optimization can:

- cover operational demand,
- protect employee contract minimums,
- reduce overtime,
- control labour cost,
- improve employee preferences,
- balance workloads,
- produce business-readable schedules for managers, site supervisors, and employees.

The correction process strengthened the project because it did not hide the original modeling weakness. Instead, the demand assumptions were audited, corrected, validated, and documented.
