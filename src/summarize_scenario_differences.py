"""
Detailed Scenario Difference Report
Project: Benchmark-Inspired Multi-Site Workforce Scheduling Optimization System

This script reads the scenario schedules already created and measures:
- exact preference score
- total preference penalty
- labour cost
- fairness score from scenario_summary.csv
- assignment differences relative to Balanced
- number of employees whose schedules changed
- tie-aware rankings

Outputs
-------
- data/output/scenario_analysis/scenario_detailed_comparison.csv
- data/output/scenario_analysis/scenario_assignment_changes.csv
"""

from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SCENARIO_DIR = (
    PROJECT_ROOT
    / "data"
    / "output"
    / "scenario_analysis"
)


SCENARIO_FILES = {
    "Balanced": "balanced_schedule.csv",
    "Cost Focused": "cost_focused_schedule.csv",
    "Employee Friendly": "employee_friendly_schedule.csv",
    "Fairness Focused": "fairness_focused_schedule.csv",
}


def assignment_set(schedule: pd.DataFrame) -> set[tuple[str, str]]:
    """Return employee-shift assignment pairs."""

    return set(
        zip(
            schedule["employee_id"],
            schedule["shift_id"],
        )
    )


def employee_shift_sets(
    schedule: pd.DataFrame,
) -> dict[str, frozenset[str]]:
    """Return each employee's set of assigned shifts."""

    return {
        employee_id: frozenset(group["shift_id"])
        for employee_id, group in schedule.groupby(
            "employee_id"
        )
    }


def calculate_exact_schedule_metrics(
    scenario_name: str,
    schedule: pd.DataFrame,
    summary_row: pd.Series,
) -> dict:
    """Calculate precise scenario metrics."""

    preference_scores = schedule["preference_score"].astype(float)

    total_preference_score = float(
        preference_scores.sum()
    )

    total_preference_penalty = float(
        (5 - preference_scores).sum()
    )

    return {
        "scenario_name": scenario_name,
        "total_labor_cost": round(
            float(summary_row["total_labor_cost"]),
            2,
        ),
        "average_preference_score_exact": round(
            float(preference_scores.mean()),
            6,
        ),
        "total_preference_score": round(
            total_preference_score,
            2,
        ),
        "total_preference_penalty": round(
            total_preference_penalty,
            2,
        ),
        "fairness_score_exact": round(
            float(summary_row["fairness_score"]),
            6,
        ),
        "coverage_rate": float(
            summary_row["coverage_rate"]
        ),
        "total_overtime_hours": float(
            summary_row["total_overtime_hours"]
        ),
        "full_time_minimum_success_rate": float(
            summary_row[
                "full_time_minimum_success_rate"
            ]
        ),
        "part_time_minimum_success_rate": float(
            summary_row[
                "part_time_minimum_success_rate"
            ]
        ),
        "assignment_count": len(schedule),
    }


def compare_to_balanced(
    scenario_name: str,
    scenario_schedule: pd.DataFrame,
    balanced_schedule: pd.DataFrame,
) -> dict:
    """Measure assignment changes relative to Balanced."""

    scenario_assignments = assignment_set(
        scenario_schedule
    )

    balanced_assignments = assignment_set(
        balanced_schedule
    )

    removed_assignments = (
        balanced_assignments - scenario_assignments
    )

    added_assignments = (
        scenario_assignments - balanced_assignments
    )

    scenario_employee_shifts = employee_shift_sets(
        scenario_schedule
    )

    balanced_employee_shifts = employee_shift_sets(
        balanced_schedule
    )

    all_employee_ids = (
        set(scenario_employee_shifts)
        | set(balanced_employee_shifts)
    )

    changed_employee_count = sum(
        scenario_employee_shifts.get(
            employee_id,
            frozenset(),
        )
        != balanced_employee_shifts.get(
            employee_id,
            frozenset(),
        )
        for employee_id in all_employee_ids
    )

    return {
        "scenario_name": scenario_name,
        "assignments_removed_vs_balanced": len(
            removed_assignments
        ),
        "assignments_added_vs_balanced": len(
            added_assignments
        ),
        "total_assignment_pair_changes": (
            len(removed_assignments)
            + len(added_assignments)
        ),
        "employees_with_changed_schedules": (
            changed_employee_count
        ),
        "identical_to_balanced": (
            scenario_assignments
            == balanced_assignments
        ),
    }


def add_tie_aware_labels(
    detailed: pd.DataFrame,
) -> pd.DataFrame:
    """Add honest best/tied labels."""

    result = detailed.copy()

    minimum_cost = result[
        "total_labor_cost"
    ].min()

    maximum_preference = result[
        "average_preference_score_exact"
    ].max()

    maximum_fairness = result[
        "fairness_score_exact"
    ].max()

    result["is_lowest_cost"] = (
        result["total_labor_cost"]
        == minimum_cost
    )

    result["is_best_preference"] = (
        result["average_preference_score_exact"]
        == maximum_preference
    )

    result["is_best_fairness"] = (
        result["fairness_score_exact"]
        == maximum_fairness
    )

    result["protected_rules_pass"] = (
        (result["coverage_rate"] == 100.0)
        & (result["total_overtime_hours"] == 0.0)
        & (
            result[
                "full_time_minimum_success_rate"
            ]
            == 100.0
        )
        & (
            result[
                "part_time_minimum_success_rate"
            ]
            == 100.0
        )
    )

    return result


def main() -> None:
    """Create the detailed scenario comparison."""

    print(
        "Creating detailed scenario comparison..."
    )

    scenario_summary = pd.read_csv(
        SCENARIO_DIR / "scenario_summary.csv"
    )

    schedules = {
        scenario_name: pd.read_csv(
            SCENARIO_DIR / filename
        )
        for scenario_name, filename
        in SCENARIO_FILES.items()
    }

    balanced_schedule = schedules["Balanced"]

    metric_records = []
    change_records = []

    for scenario_name, schedule in schedules.items():
        summary_row = scenario_summary.loc[
            scenario_summary["scenario_name"]
            == scenario_name
        ].iloc[0]

        metric_records.append(
            calculate_exact_schedule_metrics(
                scenario_name=scenario_name,
                schedule=schedule,
                summary_row=summary_row,
            )
        )

        change_records.append(
            compare_to_balanced(
                scenario_name=scenario_name,
                scenario_schedule=schedule,
                balanced_schedule=balanced_schedule,
            )
        )

    detailed = pd.DataFrame(metric_records)
    changes = pd.DataFrame(change_records)

    detailed = detailed.merge(
        changes,
        on="scenario_name",
        how="left",
    )

    detailed = add_tie_aware_labels(
        detailed=detailed
    )

    detailed_path = (
        SCENARIO_DIR
        / "scenario_detailed_comparison.csv"
    )

    changes_path = (
        SCENARIO_DIR
        / "scenario_assignment_changes.csv"
    )

    detailed.to_csv(
        detailed_path,
        index=False,
    )

    changes.to_csv(
        changes_path,
        index=False,
    )

    print(
        f"Saved detailed comparison: "
        f"{detailed_path}"
    )

    print(
        f"Saved assignment changes: "
        f"{changes_path}"
    )

    print("\nDetailed Scenario Comparison")
    print("----------------------------")
    print(detailed.to_string(index=False))

    lowest_cost = detailed.loc[
        detailed["is_lowest_cost"],
        "scenario_name",
    ].tolist()

    best_preference = detailed.loc[
        detailed["is_best_preference"],
        "scenario_name",
    ].tolist()

    best_fairness = detailed.loc[
        detailed["is_best_fairness"],
        "scenario_name",
    ].tolist()

    print("\nTie-Aware Findings")
    print("------------------")
    print(
        "Lowest cost scenario(s): "
        + ", ".join(lowest_cost)
    )
    print(
        "Best preference scenario(s): "
        + ", ".join(best_preference)
    )
    print(
        "Best fairness scenario(s): "
        + ", ".join(best_fairness)
    )

    identical_scenarios = detailed.loc[
        detailed["identical_to_balanced"],
        "scenario_name",
    ].tolist()

    print(
        "Schedules identical to Balanced: "
        + ", ".join(identical_scenarios)
    )

    print(
        "Protected rules pass in every scenario: "
        f"{detailed['protected_rules_pass'].all()}"
    )

    print(
        "\nDetailed scenario comparison complete."
    )


if __name__ == "__main__":
    main()
