# Benchmark Study and Validation Plan

## Project

Benchmark-Inspired Multi-Site Workforce Scheduling Optimization System

---

## 1. Purpose

This report explains how public workforce scheduling benchmark data was used in the project and why the benchmark instances were kept separate from the main business scheduling model.

The benchmark study serves three purposes:

1. show that the project was informed by established scheduling research,
2. test data-parsing and structural-analysis methods on public instances,
3. identify differences between interval-based academic benchmarks and the simplified business model used in the final optimizer.

---

## 2. Benchmark Source

The project uses selected Multi-Activity, Multi-Day Shift Scheduling Problem instances.

The selected files include:

```text
data/benchmarks/raw/
    5_7_10_2.txt
    5_7_10_2.ros
    15_7_30_4.txt
    15_7_30_4.ros
    ProblemDefinition.pdf
    Multi-activity, Multi-day Shift Scheduling Instances 1..225.pdf
```

Processed versions are stored in:

```text
data/benchmarks/processed/
```

The two selected instances are:

| Instance | Days | Staff | Tasks |
|---|---:|---:|---:|
| 5_7_10_2 | 7 | 10 | 2 |
| 15_7_30_4 | 7 | 30 | 4 |

---

## 3. Benchmark Structure

The MATSP benchmark represents workforce demand using smaller time intervals.

Employees may:

- perform different activities,
- switch tasks during the day,
- work activity sequences,
- satisfy demand at interval level,
- be constrained by minimum and maximum working durations.

This is different from the final business model, which uses aggregated shift rows.

---

## 4. Main Business Model Structure

The final business model uses:

- 14 days,
- 4 service sites,
- fixed 8-hour shifts,
- one role and one required skill per shift row,
- exact staffing requirements,
- employee availability,
- Full-Time and Part-Time contracts,
- labour cost,
- employee preferences,
- workload fairness.

A business shift is represented as one complete assignment opportunity.

For example:

```text
Day 1
Morning
Site 1
Security Guard
Required staff = 3
```

The current model assumes each selected employee works the complete 8-hour shift.

---

## 5. Important Task-Switching Difference

The benchmark may allow one employee to change tasks during the same broader working period.

For example:

| Time | Task |
|---|---|
| 06:00–10:00 | Task 1 |
| 10:00–14:00 | Task 2 |

This could be performed by one employee in the original interval-based benchmark.

However, after aggregation, the data may appear as:

```text
Morning — Task 1 — required_staff = 1
Morning — Task 2 — required_staff = 1
```

In the simplified shift model, those rows normally represent two separate staffing positions because the model does not contain internal task-switching intervals.

Therefore:

> One employee cannot automatically fill both aggregated rows unless the optimization model explicitly represents task changes within the shift.

---

## 6. Why the Benchmark Was Not Forced into the Business Model

Direct conversion would create a structural mismatch.

### Original benchmark

- interval-based demand,
- multiple tasks,
- task switching,
- activity sequences,
- detailed working-time structure.

### Final business model

- fixed 8-hour shifts,
- one assignment per shift row,
- no internal task switching,
- one shift per employee per day,
- business-oriented contract policy.

A forced conversion could incorrectly:

- double-count staffing demand,
- remove valid task-switching flexibility,
- make the benchmark look harder than it is,
- create an unfair comparison,
- produce claims that are not academically defensible.

For this reason, the benchmark is treated as a related but separate scheduling study.

---

## 7. Benchmark Processing Work

Two scripts were created:

```text
src/benchmark_parser.py
src/benchmark_shift_converter.py
```

The parser extracts:

- instance metadata,
- staff information,
- minimum and maximum work limits,
- tasks,
- interval demand,
- benchmark structure.

The converter creates simplified CSV outputs for inspection.

Processed files include staff, interval, demand, and summary tables.

The converter is useful for understanding the benchmark, but its output is not treated as an exact equivalent of the original mathematical problem.

---

## 8. Conversion Validation

The conversion process checks:

- instance name,
- planning days,
- number of tasks,
- expected shift-row count,
- actual shift-row count,
- interval counts,
- minimum and maximum coverage,
- demand hours,
- simplified required staffing.

These checks confirm that the converter reads the files consistently.

They do not prove that the simplified model preserves all benchmark flexibility.

---

## 9. Example Structural Limitation

Suppose the original benchmark has:

```text
32 intervals in a Morning period
Task 1 required during the first 16 intervals
Task 2 required during the next 16 intervals
```

The original benchmark might assign one employee:

```text
Task 1 for first half
Task 2 for second half
```

A simplified converter may create:

```text
Morning — Task 1
Morning — Task 2
```

If both rows are treated as full simultaneous shifts, the simplified model would require two employees.

That would overstate the staffing requirement.

This is why the converter output is used for structural analysis rather than direct final-model validation.

---

## 10. What Was Validated

The benchmark study successfully validates that the project can:

- read public scheduling instances,
- interpret staff limits,
- interpret interval demand,
- identify task structures,
- convert selected elements into tabular form,
- compare benchmark assumptions with business-model assumptions,
- document model limitations honestly.

---

## 11. What Was Not Claimed

The project does not claim that:

- the business optimizer exactly solves the original MATSP formulation,
- the simplified converter preserves task-switching flexibility,
- the final business schedule matches best-known benchmark solutions,
- the project improves published benchmark results,
- the aggregated model is mathematically equivalent to the original benchmark.

These claims would require a separate interval-based optimization model.

---

## 12. Possible Future Extension

A future benchmark extension could build a dedicated interval-based model with variables such as:

\[
y_{e,t,a}
=
\begin{cases}
1, & \text{if employee } e \text{ performs activity } a \text{ at interval } t \\
0, & \text{otherwise}
\end{cases}
\]

This model could include:

- interval-level coverage,
- task switching,
- work blocks,
- break placement,
- minimum and maximum shift duration,
- activity continuity,
- benchmark objective values.

That extension would be solved separately from the business model.

---

## 13. Final Benchmark Positioning

The correct project statement is:

> The main system solves a business-oriented multi-site workforce scheduling problem using fixed shifts, contracts, skills, availability, preferences, labour cost, and fairness. Public MATSP benchmark instances were separately parsed and analyzed to study interval-based multi-activity scheduling. Because those benchmarks permit finer task structures and possible task switching, they were not forced into the aggregated business-shift model.

---

## 14. Portfolio Value

The benchmark study strengthens the project because it shows:

- awareness of scheduling research,
- ability to read formal problem definitions,
- ability to process non-standard benchmark files,
- understanding of model equivalence,
- understanding of aggregation risk,
- honest limitation reporting,
- separation between academic benchmark structures and business implementation.

This is more credible than claiming that structurally different models are directly comparable.

---

## 15. Final Conclusion

The benchmark work is complete as a structural study.

The final project uses the benchmark to support research awareness and model-design reasoning, not to create a misleading performance comparison.

The main business optimizer and the MATSP benchmark study should remain separate unless a dedicated interval-based task-switching model is implemented in a future extension.
