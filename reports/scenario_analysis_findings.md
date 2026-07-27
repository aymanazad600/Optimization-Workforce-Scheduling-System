# Scenario Analysis Findings

## Project

Benchmark-Inspired Multi-Site Workforce Scheduling Optimization System

---

## Purpose

This report evaluates how the final workforce schedule changes under different lower-priority management preferences.

All scenarios preserve the same protected business rules:

- exact staffing coverage,
- Full-Time minimum of 64 hours over two weeks,
- Part-Time operational minimum of 40 hours over two weeks,
- Full-Time-first allocation toward 80 hours,
- zero overtime where feasible,
- employee availability,
- role and skill eligibility,
- one shift per employee per day,
- night-to-next-morning rest protection.

The scenarios differ only in how the final optimization stage weighs:

- labour cost,
- employee preference,
- skill depth,
- workload fairness within comparable groups.

---

## Final Scenarios

| Scenario | Main Emphasis |
|---|---|
| Balanced | Moderate trade-off between cost, preference, skill use, and fairness |
| Cost Focused | Stronger emphasis on minimizing labour cost |
| Employee Friendly | Stronger emphasis on employee preference |
| Fairness Focused | Stronger emphasis on workload balance |

---

## Protected Results

Every scenario achieved:

| Protected Measure | Result |
|---|---:|
| Coverage rate | 100% |
| Understaffed shifts | 0 |
| Overtime hours | 0 |
| Full-Time minimum success | 100% |
| Part-Time minimum success | 100% |
| Total Full-Time hours | 2,856 |
| Full-Time range | 64–80 hours |
| Part-Time range | 40–40 hours |

This means scenario weights did not override critical operational or contract rules.

---

## Scenario Results

| Scenario | Labour Cost | Exact Preference Score | Preference Penalty | Fairness Score |
|---|---:|---:|---:|---:|
| Balanced | $79,208.56 | 3.409292 | 719 | 97.82 |
| Cost Focused | $79,199.84 | 3.407080 | 720 | 97.82 |
| Employee Friendly | $79,262.32 | 3.413717 | 717 | 97.82 |
| Fairness Focused | $79,208.56 | 3.409292 | 719 | 97.82 |

---

## Cost-Focused Scenario

The Cost-Focused scenario produced the lowest labour cost:

```text
$79,199.84
```

Compared with Balanced:

```text
$79,208.56 - $79,199.84 = $8.72
```

The saving is small because the higher-priority rules already fix:

- total coverage,
- total Full-Time hours,
- total Part-Time hours,
- zero overtime.

The Cost-Focused scenario therefore has limited remaining flexibility.

It also produced a slightly lower exact preference score:

```text
Balanced:      3.409292
Cost Focused:  3.407080
```

---

## Employee-Friendly Scenario

The Employee-Friendly scenario achieved the highest exact preference score:

```text
3.413717
```

It also produced the lowest total preference penalty:

```text
717
```

Its labour cost was:

```text
$79,262.32
```

Compared with Balanced:

```text
$79,262.32 - $79,208.56 = $53.76
```

This shows that a small increase in cost can improve employee preference satisfaction.

---

## Fairness-Focused Scenario

The Fairness-Focused scenario produced the same final fairness score as the other scenarios:

```text
97.82
```

This does not mean the schedules were identical.

Compared with Balanced, the Fairness-Focused scenario changed:

- 225 assignments removed,
- 225 assignments added,
- 450 employee-shift assignment-pair changes,
- 59 employees with different schedules.

The workload-hour distribution did not improve because the lexicographic model had already produced a highly balanced allocation:

- every Part-Time employee received exactly 40 hours,
- every Full-Time employee remained between 64 and 80 hours,
- workload fairness was already near its practical maximum under the protected rules.

---

## Assignment Differences

The scenario schedules were structurally different even when rounded KPIs appeared identical.

| Scenario | Assignment-Pair Changes vs Balanced | Employees with Changed Schedules |
|---|---:|---:|
| Balanced | 0 | 0 |
| Cost Focused | 436 | 59 |
| Employee Friendly | 492 | 60 |
| Fairness Focused | 450 | 59 |

This is an important finding:

> Similar KPI values do not necessarily mean identical schedules.

Different objective weights can produce different employee-shift combinations while preserving the same coverage, contract compliance, and overtime results.

---

## Tie-Aware Interpretation

The final tie-aware conclusions are:

| Category | Best Scenario |
|---|---|
| Lowest labour cost | Cost Focused |
| Best employee preference | Employee Friendly |
| Best fairness | All scenarios tied |
| Recommended operating schedule | Balanced |

The earlier method of selecting Cost Focused as “best preference” was misleading because the rounded preference scores were tied. The detailed analysis corrected this by using exact values.

---

## Recommended Scenario

The Balanced scenario is retained as the final recommended schedule.

It provides:

- 100% coverage,
- zero overtime,
- complete Full-Time minimum compliance,
- complete Part-Time minimum compliance,
- strong employee preference satisfaction,
- strong workload fairness,
- labour cost close to the lowest-cost scenario.

The additional saving from Cost Focused is only:

```text
$8.72
```

The Employee-Friendly scenario improves preference slightly but costs:

```text
$53.76 more than Balanced
```

Balanced therefore provides the clearest compromise between business cost and employee experience.

---

## Final Scenario Conclusion

The scenario analysis demonstrates solution stability.

Changing lower-priority management weights did not affect:

- coverage,
- overtime,
- contract minimums,
- Full-Time-first allocation.

It changed:

- which eligible employees received particular shifts,
- labour cost by a small amount,
- exact employee preference satisfaction.

The final cost range across all scenarios was:

```text
$79,262.32 - $79,199.84 = $62.48
```

This narrow range shows that the final schedule is robust. Once the protected business rules are fixed, the remaining management preferences influence assignment details without destabilizing the overall operation.
