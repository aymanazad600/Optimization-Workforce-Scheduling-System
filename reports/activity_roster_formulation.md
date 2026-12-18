# Mathematical formulation · Multi-activity roster

[Return to the handoff](../README.md#the-15-minute-roster) · [Input instance](../benchmark_case_study/data/raw/5_7_10_2.xml) · [Python implementation](../benchmark_case_study/src/solve_benchmark.py)

The model chooses both **when employees work** and **what they do during each shift**. The seven-day horizon starts at 06:00 on 1 January 2018. Each of its 672 intervals lasts 15 minutes.

## 1. Choose shifts

Let $E$ contain the ten employees, $T$ the intervals and $A$ the two activities. A candidate shift $s$ covers a set of consecutive intervals $T_s$ and starts on calendar day $d(s)$. Construct candidates inside the horizon with permitted start times and lengths of 24 to 40 intervals (6 to 10 hours).

Set $x_{es}=1$ when employee $e$ takes shift $s$, and 0 otherwise. For every employee and day $d$, at most one shift can start that day.

$$
\sum_{s:d(s)=d} x_{es} \le 1
$$

For each pair of overlapping shifts or shifts separated by less than 56 intervals (14 hours), impose $x_{es}+x_{es'}\le 1$. For any six consecutive calendar days, at most five shifts may start for the same employee. Employee-specific workload bounds $L_e$ and $U_e$ are in minutes.

$$
L_e \le 15\sum_s |T_s|x_{es} \le U_e
$$

## 2. Assign one activity at a time

The binary variable $y_{eta}$ records whether employee $e$ works on activity $a$ in interval $t$. Matching activity assignments to selected shifts prevents work outside a shift and double assignments within it.

$$
\sum_{a\in A} y_{eta} = \sum_{s:t\in T_s} x_{es}
$$

A new activity must continue for at least four intervals. With $y$ defined as zero outside the horizon, an equivalent way to express this rule is

$$
y_{e,t+k,a} \ge y_{eta}-y_{e,t-1,a}, \qquad k\in\{0,1,2,3\}.
$$

At 15:45 on day one, Employee 8 switches to Activity 2 and stays on it until 19:00. Employee 1 takes Activity 1. Each assignment lasts longer than one hour.

## 3. Match staffing requirements

Let $m_{ta}$ be the minimum headcount, $M_{ta}$ the preferred maximum and $w_{ta}$ the excess-staffing weight. The assigned count $n_{ta}$ must meet the minimum. Excess above the preferred maximum incurs a squared penalty.

$$
n_{ta}=\sum_{e\in E} y_{eta} \ge m_{ta}, \qquad z_{ta}=\max(0,n_{ta}-M_{ta})
$$

$$
\min \sum_{t\in T}\sum_{a\in A} w_{ta} z_{ta}^{2}
$$

For example, two extra people in one interval incur four times the penalty of one extra person at the same weight.

## 4. Verify the result

The [saved solver run](../benchmark_case_study/data/output/benchmark_solution_optimal_0/solver_summary.txt) reports an objective and lower bound of zero. All penalty terms are nonnegative, so this roster is optimal for this instance and objective.

The [independent verifier](../benchmark_case_study/src/verify_benchmark_solution.py) rebuilt the roster from the exports. It found 1,208 worked quarter-hours (302 hours) across 35 shifts. **1,344 coverage checks** count activity and time combinations, including intervals requiring nobody. The two counts measure different things.

[Verification report](../benchmark_case_study/data/output/benchmark_solution_optimal_0/verification_report.txt) · [Coverage by interval](../benchmark_case_study/data/output/benchmark_solution_optimal_0/coverage_results.csv) · [Four-site formulation](mathematical_formulation.md)
