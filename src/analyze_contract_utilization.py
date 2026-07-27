"""
Final Contract Utilization Analysis
Project: Benchmark-Inspired Multi-Site Workforce Scheduling Optimization System

This script evaluates how well the baseline and optimized schedules satisfy
the final two-week contract policy.

Final targets
-------------
Full-Time minimum: 64 hours
Full-Time preferred target: 80 hours
Part-Time stated minimum: 38 hours
Part-Time operational minimum: 40 hours because all shifts are 8 hours

Outputs
-------
- data/output/contract_utilization_by_employee.csv
- data/output/contract_utilization_summary.csv
- data/output/contract_utilization_by_role.csv
"""

from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SYNTHETIC_DATA_DIR = PROJECT_ROOT / "data" / "synthetic"
OUTPUT_DIR = PROJECT_ROOT / "data" / "output"


FULL_TIME_MIN_TARGET_2W = 64
FULL_TIME_IDEAL_TARGET_2W = 80
PART_TIME_STATED_MIN_TARGET_2W = 38
PART_TIME_OPERATIONAL_MIN_TARGET_2W = 40


def ensure_output_directory() -> None:
    """Create the output directory if required."""

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def load_data() -> dict[str, pd.DataFrame]:
    """Load employee and final schedule files."""

    return {
        "employees": pd.read_csv(
            SYNTHETIC_DATA_DIR / "employees.csv"
        ),
        "baseline_schedule": pd.read_csv(
            OUTPUT_DIR / "baseline_schedule.csv"
        ),
        "optimized_schedule": pd.read_csv(
            OUTPUT_DIR / "optimized_schedule.csv"
        ),
    }


def get_contract_targets(contract_type: str) -> tuple[int, int | None]:
    """Return minimum and preferred targets for a contract type."""

    if contract_type == "Full-Time":
        return (
            FULL_TIME_MIN_TARGET_2W,
            FULL_TIME_IDEAL_TARGET_2W,
        )

    return (
        PART_TIME_OPERATIONAL_MIN_TARGET_2W,
        None,
    )


def summarize_schedule_by_employee(
    schedule: pd.DataFrame,
    schedule_type: str,
) -> pd.DataFrame:
    """Aggregate one schedule to employee level."""

    summary = (
        schedule.groupby(
            [
                "employee_id",
                "employee_name",
                "contract_type",
            ]
        )
        .agg(
            total_hours=("assigned_hours", "sum"),
            shift_count=("shift_id", "count"),
            overtime_hours=("overtime_hours", "sum"),
            average_preference_score=(
                "preference_score",
                "mean",
            ),
            total_labor_cost=("assignment_cost", "sum"),
        )
        .reset_index()
    )

    summary["schedule_type"] = schedule_type

    return summary


def build_employee_utilization(
    employees: pd.DataFrame,
    baseline_schedule: pd.DataFrame,
    optimized_schedule: pd.DataFrame,
) -> pd.DataFrame:
    """Create one utilization row per employee and schedule."""

    employee_columns = [
        "employee_id",
        "employee_name",
        "primary_role",
        "contract_type",
        "max_weekly_hours",
        "max_overtime_hours",
    ]

    employee_master = employees[employee_columns].copy()

    baseline_summary = summarize_schedule_by_employee(
        schedule=baseline_schedule,
        schedule_type="Baseline",
    )

    optimized_summary = summarize_schedule_by_employee(
        schedule=optimized_schedule,
        schedule_type="Optimized",
    )

    combined_schedule_summary = pd.concat(
        [baseline_summary, optimized_summary],
        ignore_index=True,
    )

    schedule_types = pd.DataFrame(
        {"schedule_type": ["Baseline", "Optimized"]}
    )

    employee_master["_join_key"] = 1
    schedule_types["_join_key"] = 1

    complete_employee_schedule_grid = (
        employee_master.merge(
            schedule_types,
            on="_join_key",
            how="outer",
        )
        .drop(columns="_join_key")
    )

    utilization = complete_employee_schedule_grid.merge(
        combined_schedule_summary,
        on=[
            "employee_id",
            "employee_name",
            "contract_type",
            "schedule_type",
        ],
        how="left",
    )

    numeric_columns = [
        "total_hours",
        "shift_count",
        "overtime_hours",
        "average_preference_score",
        "total_labor_cost",
    ]

    utilization[numeric_columns] = (
        utilization[numeric_columns].fillna(0)
    )

    target_values = utilization["contract_type"].apply(
        get_contract_targets
    )

    utilization["minimum_target_hours"] = (
        target_values.apply(lambda value: value[0])
    )

    utilization["preferred_target_hours"] = (
        target_values.apply(lambda value: value[1])
    )

    utilization["hours_above_or_below_minimum"] = (
        utilization["total_hours"]
        - utilization["minimum_target_hours"]
    )

    utilization["meets_minimum_target"] = (
        utilization["total_hours"]
        >= utilization["minimum_target_hours"]
    )

    utilization["meets_full_time_ideal"] = (
        (
            utilization["contract_type"] == "Full-Time"
        )
        & (
            utilization["total_hours"]
            >= FULL_TIME_IDEAL_TARGET_2W
        )
    )

    utilization["exceeds_full_time_ideal"] = (
        (
            utilization["contract_type"] == "Full-Time"
        )
        & (
            utilization["total_hours"]
            > FULL_TIME_IDEAL_TARGET_2W
        )
    )

    utilization["utilization_status"] = utilization.apply(
        classify_utilization_status,
        axis=1,
    )

    utilization["average_preference_score"] = (
        utilization["average_preference_score"].round(2)
    )

    utilization["total_labor_cost"] = (
        utilization["total_labor_cost"].round(2)
    )

    return utilization.sort_values(
        [
            "schedule_type",
            "contract_type",
            "primary_role",
            "employee_id",
        ]
    )


def classify_utilization_status(row: pd.Series) -> str:
    """Create a readable contract-utilization status."""

    total_hours = float(row["total_hours"])
    contract_type = row["contract_type"]

    if contract_type == "Full-Time":
        if total_hours < FULL_TIME_MIN_TARGET_2W:
            return "Below Full-Time minimum"

        if total_hours == FULL_TIME_IDEAL_TARGET_2W:
            return "Reached Full-Time preferred target"

        if total_hours > FULL_TIME_IDEAL_TARGET_2W:
            return "Above Full-Time preferred target"

        return "Met Full-Time minimum"

    if total_hours < PART_TIME_OPERATIONAL_MIN_TARGET_2W:
        return "Below Part-Time operational minimum"

    return "Met Part-Time operational minimum"


def build_contract_summary(
    utilization: pd.DataFrame,
) -> pd.DataFrame:
    """Summarize contract utilization by schedule and contract type."""

    records = []

    for (
        schedule_type,
        contract_type,
    ), group in utilization.groupby(
        ["schedule_type", "contract_type"]
    ):
        employee_count = len(group)
        minimum_success_count = int(
            group["meets_minimum_target"].sum()
        )

        full_time_ideal_count = (
            int(group["meets_full_time_ideal"].sum())
            if contract_type == "Full-Time"
            else None
        )

        records.append(
            {
                "schedule_type": schedule_type,
                "contract_type": contract_type,
                "employee_count": employee_count,
                "minimum_target_per_employee": int(
                    group["minimum_target_hours"].iloc[0]
                ),
                "preferred_target_per_employee": (
                    FULL_TIME_IDEAL_TARGET_2W
                    if contract_type == "Full-Time"
                    else None
                ),
                "average_hours": round(
                    group["total_hours"].mean(),
                    2,
                ),
                "median_hours": round(
                    group["total_hours"].median(),
                    2,
                ),
                "minimum_hours": round(
                    group["total_hours"].min(),
                    2,
                ),
                "maximum_hours": round(
                    group["total_hours"].max(),
                    2,
                ),
                "standard_deviation_hours": round(
                    group["total_hours"].std(ddof=0),
                    2,
                ),
                "employees_meeting_minimum": (
                    minimum_success_count
                ),
                "employees_below_minimum": (
                    employee_count - minimum_success_count
                ),
                "minimum_success_rate": round(
                    minimum_success_count
                    / employee_count
                    * 100,
                    2,
                ),
                "employees_reaching_full_time_ideal": (
                    full_time_ideal_count
                ),
                "total_scheduled_hours": round(
                    group["total_hours"].sum(),
                    2,
                ),
                "total_overtime_hours": round(
                    group["overtime_hours"].sum(),
                    2,
                ),
                "average_preference_score": round(
                    group["average_preference_score"].mean(),
                    2,
                ),
                "total_labor_cost": round(
                    group["total_labor_cost"].sum(),
                    2,
                ),
            }
        )

    return pd.DataFrame(records).sort_values(
        ["schedule_type", "contract_type"]
    )


def build_role_summary(
    utilization: pd.DataFrame,
) -> pd.DataFrame:
    """Summarize utilization by role and contract type."""

    role_summary = (
        utilization.groupby(
            [
                "schedule_type",
                "primary_role",
                "contract_type",
            ]
        )
        .agg(
            employee_count=("employee_id", "count"),
            total_scheduled_hours=("total_hours", "sum"),
            average_hours=("total_hours", "mean"),
            minimum_hours=("total_hours", "min"),
            maximum_hours=("total_hours", "max"),
            employees_meeting_minimum=(
                "meets_minimum_target",
                "sum",
            ),
            total_overtime_hours=(
                "overtime_hours",
                "sum",
            ),
            average_preference_score=(
                "average_preference_score",
                "mean",
            ),
        )
        .reset_index()
    )

    role_summary["employees_below_minimum"] = (
        role_summary["employee_count"]
        - role_summary["employees_meeting_minimum"]
    )

    role_summary["minimum_success_rate"] = (
        role_summary["employees_meeting_minimum"]
        / role_summary["employee_count"]
        * 100
    )

    rounding_columns = [
        "total_scheduled_hours",
        "average_hours",
        "minimum_hours",
        "maximum_hours",
        "total_overtime_hours",
        "average_preference_score",
        "minimum_success_rate",
    ]

    role_summary[rounding_columns] = (
        role_summary[rounding_columns].round(2)
    )

    return role_summary.sort_values(
        [
            "schedule_type",
            "primary_role",
            "contract_type",
        ]
    )


def validate_optimized_contract_results(
    utilization: pd.DataFrame,
) -> None:
    """Stop if the optimized schedule violates final contract rules."""

    optimized = utilization.loc[
        utilization["schedule_type"] == "Optimized"
    ]

    optimized_full_time = optimized.loc[
        optimized["contract_type"] == "Full-Time"
    ]

    optimized_part_time = optimized.loc[
        optimized["contract_type"] == "Part-Time"
    ]

    failed_checks = []

    if not optimized_full_time[
        "meets_minimum_target"
    ].all():
        failed_checks.append(
            "one or more Full-Time employees are below 64 hours"
        )

    if optimized_full_time[
        "exceeds_full_time_ideal"
    ].any():
        failed_checks.append(
            "one or more Full-Time employees exceed 80 hours"
        )

    if not optimized_part_time[
        "meets_minimum_target"
    ].all():
        failed_checks.append(
            "one or more Part-Time employees are below 40 hours"
        )

    if failed_checks:
        raise RuntimeError(
            "Optimized contract validation failed: "
            + "; ".join(failed_checks)
        )

    print("\nFINAL CONTRACT VALIDATION")
    print("-------------------------")
    print(
        "PASS: All Full-Time employees receive "
        "64–80 hours"
    )
    print(
        "PASS: All Part-Time employees receive "
        "at least 40 operational hours"
    )
    print(
        "PASS: The stated 38-hour Part-Time target "
        "is met through five 8-hour shifts"
    )


def save_outputs(
    utilization: pd.DataFrame,
    contract_summary: pd.DataFrame,
    role_summary: pd.DataFrame,
) -> None:
    """Save final contract utilization outputs."""

    output_files = {
        "employee utilization": (
            OUTPUT_DIR
            / "contract_utilization_by_employee.csv"
        ),
        "contract summary": (
            OUTPUT_DIR
            / "contract_utilization_summary.csv"
        ),
        "role summary": (
            OUTPUT_DIR
            / "contract_utilization_by_role.csv"
        ),
    }

    utilization.to_csv(
        output_files["employee utilization"],
        index=False,
    )

    contract_summary.to_csv(
        output_files["contract summary"],
        index=False,
    )

    role_summary.to_csv(
        output_files["role summary"],
        index=False,
    )

    for label, path in output_files.items():
        print(f"Saved {label}: {path}")


def print_summary(
    contract_summary: pd.DataFrame,
    role_summary: pd.DataFrame,
    utilization: pd.DataFrame,
) -> None:
    """Print final utilization findings."""

    print("\nContract Utilization Summary")
    print("----------------------------")
    print(contract_summary.to_string(index=False))

    print("\nRole-Level Contract Summary")
    print("---------------------------")
    print(role_summary.to_string(index=False))

    below_minimum = utilization.loc[
        ~utilization["meets_minimum_target"]
    ]

    print("\nEmployees Below Contract Minimum")
    print("--------------------------------")

    if below_minimum.empty:
        print("None")
    else:
        print(
            below_minimum[
                [
                    "schedule_type",
                    "employee_id",
                    "employee_name",
                    "primary_role",
                    "contract_type",
                    "total_hours",
                    "minimum_target_hours",
                    "hours_above_or_below_minimum",
                ]
            ].to_string(index=False)
        )


def main() -> None:
    """Run final contract utilization analysis."""

    ensure_output_directory()

    print("Analyzing final contract utilization...")

    data = load_data()

    utilization = build_employee_utilization(
        employees=data["employees"],
        baseline_schedule=data["baseline_schedule"],
        optimized_schedule=data["optimized_schedule"],
    )

    contract_summary = build_contract_summary(
        utilization=utilization
    )

    role_summary = build_role_summary(
        utilization=utilization
    )

    validate_optimized_contract_results(
        utilization=utilization
    )

    save_outputs(
        utilization=utilization,
        contract_summary=contract_summary,
        role_summary=role_summary,
    )

    print_summary(
        contract_summary=contract_summary,
        role_summary=role_summary,
        utilization=utilization,
    )

    print("\nFinal contract utilization analysis complete.")


if __name__ == "__main__":
    main()
