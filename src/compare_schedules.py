"""
Final Baseline vs Optimized Schedule Comparison
Project: Benchmark-Inspired Multi-Site Workforce Scheduling Optimization System

This script compares the final operational greedy baseline with the final
lexicographic CP-SAT schedule using consistent KPIs and contract targets.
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
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def load_data() -> dict[str, pd.DataFrame]:
    return {
        "employees": pd.read_csv(SYNTHETIC_DATA_DIR / "employees.csv"),
        "baseline_schedule": pd.read_csv(OUTPUT_DIR / "baseline_schedule.csv"),
        "optimized_schedule": pd.read_csv(OUTPUT_DIR / "optimized_schedule.csv"),
        "baseline_kpis": pd.read_csv(OUTPUT_DIR / "baseline_kpis.csv"),
        "optimized_kpis": pd.read_csv(OUTPUT_DIR / "optimized_kpis.csv"),
    }


def minimum_target_for_contract(contract_type: str) -> int:
    return (
        FULL_TIME_MIN_TARGET_2W
        if contract_type == "Full-Time"
        else PART_TIME_OPERATIONAL_MIN_TARGET_2W
    )


def build_employee_workload_comparison(
    employees: pd.DataFrame,
    baseline_schedule: pd.DataFrame,
    optimized_schedule: pd.DataFrame,
) -> pd.DataFrame:
    employee_workload = employees[
        ["employee_id", "employee_name", "primary_role", "contract_type"]
    ].copy()

    baseline_hours = (
        baseline_schedule.groupby("employee_id")
        .agg(
            baseline_hours=("assigned_hours", "sum"),
            baseline_shift_count=("shift_id", "count"),
            baseline_overtime_hours=("overtime_hours", "sum"),
            baseline_average_preference=("preference_score", "mean"),
        )
        .reset_index()
    )

    optimized_hours = (
        optimized_schedule.groupby("employee_id")
        .agg(
            optimized_hours=("assigned_hours", "sum"),
            optimized_shift_count=("shift_id", "count"),
            optimized_overtime_hours=("overtime_hours", "sum"),
            optimized_average_preference=("preference_score", "mean"),
        )
        .reset_index()
    )

    employee_workload = employee_workload.merge(
        baseline_hours, on="employee_id", how="left"
    )
    employee_workload = employee_workload.merge(
        optimized_hours, on="employee_id", how="left"
    )

    numeric_columns = [
        "baseline_hours",
        "baseline_shift_count",
        "baseline_overtime_hours",
        "baseline_average_preference",
        "optimized_hours",
        "optimized_shift_count",
        "optimized_overtime_hours",
        "optimized_average_preference",
    ]
    employee_workload[numeric_columns] = (
        employee_workload[numeric_columns].fillna(0)
    )

    employee_workload["minimum_target_hours"] = (
        employee_workload["contract_type"].apply(minimum_target_for_contract)
    )
    employee_workload["baseline_meets_minimum"] = (
        employee_workload["baseline_hours"]
        >= employee_workload["minimum_target_hours"]
    )
    employee_workload["optimized_meets_minimum"] = (
        employee_workload["optimized_hours"]
        >= employee_workload["minimum_target_hours"]
    )
    employee_workload["hour_change"] = (
        employee_workload["optimized_hours"]
        - employee_workload["baseline_hours"]
    )
    employee_workload["preference_score_change"] = (
        employee_workload["optimized_average_preference"]
        - employee_workload["baseline_average_preference"]
    )

    return employee_workload.sort_values(
        ["contract_type", "primary_role", "employee_id"]
    )


def build_workload_summary(
    employee_workload: pd.DataFrame,
) -> pd.DataFrame:
    records = []

    for schedule_name, hours_column, minimum_column in [
        ("Baseline", "baseline_hours", "baseline_meets_minimum"),
        ("Optimized", "optimized_hours", "optimized_meets_minimum"),
    ]:
        for contract_type, group in employee_workload.groupby("contract_type"):
            employee_count = len(group)
            meeting_count = int(group[minimum_column].sum())

            records.append(
                {
                    "schedule_type": schedule_name,
                    "contract_type": contract_type,
                    "employee_count": employee_count,
                    "average_hours": round(group[hours_column].mean(), 2),
                    "median_hours": round(group[hours_column].median(), 2),
                    "minimum_hours": round(group[hours_column].min(), 2),
                    "maximum_hours": round(group[hours_column].max(), 2),
                    "standard_deviation_hours": round(
                        group[hours_column].std(ddof=0), 2
                    ),
                    "employees_meeting_minimum": meeting_count,
                    "minimum_success_rate": round(
                        meeting_count / employee_count * 100, 2
                    ),
                }
            )

    return pd.DataFrame(records)


def build_combined_kpis(
    baseline_kpis: pd.DataFrame,
    optimized_kpis: pd.DataFrame,
    workload_summary: pd.DataFrame,
) -> pd.DataFrame:
    baseline = baseline_kpis.iloc[0]
    optimized = optimized_kpis.iloc[0]

    def success_rate(schedule_type: str, contract_type: str) -> float:
        result = workload_summary.loc[
            (workload_summary["schedule_type"] == schedule_type)
            & (workload_summary["contract_type"] == contract_type),
            "minimum_success_rate",
        ]
        return 0.0 if result.empty else float(result.iloc[0])

    rows = [
        {
            "schedule_type": "Baseline",
            "method": baseline.get(
                "baseline_method", "Operational greedy heuristic"
            ),
            "total_labor_cost": float(baseline["total_labor_cost"]),
            "total_overtime_hours": float(baseline["total_overtime_hours"]),
            "coverage_rate": float(baseline["coverage_rate"]),
            "understaffed_shifts": int(baseline["understaffed_shifts"]),
            "average_preference_score": float(
                baseline["average_preference_score"]
            ),
            "fairness_score": float(baseline["fairness_score"]),
            "full_time_minimum_success_rate": success_rate(
                "Baseline", "Full-Time"
            ),
            "part_time_minimum_success_rate": success_rate(
                "Baseline", "Part-Time"
            ),
            "runtime_seconds": float(baseline["solver_runtime_seconds"]),
        },
        {
            "schedule_type": "Optimized",
            "method": optimized.get(
                "optimization_method", "Lexicographic CP-SAT"
            ),
            "total_labor_cost": float(optimized["total_labor_cost"]),
            "total_overtime_hours": float(optimized["total_overtime_hours"]),
            "coverage_rate": float(optimized["coverage_rate"]),
            "understaffed_shifts": int(optimized["understaffed_shifts"]),
            "average_preference_score": float(
                optimized["average_preference_score"]
            ),
            "fairness_score": float(optimized["fairness_score"]),
            "full_time_minimum_success_rate": success_rate(
                "Optimized", "Full-Time"
            ),
            "part_time_minimum_success_rate": success_rate(
                "Optimized", "Part-Time"
            ),
            "runtime_seconds": float(optimized["solver_runtime_seconds"]),
        },
    ]

    return pd.DataFrame(rows)


def compare_metric(
    metric: str,
    display_name: str,
    baseline_value: float,
    optimized_value: float,
    direction: str,
) -> dict:
    raw_change = optimized_value - baseline_value
    percent_change = (
        raw_change / abs(baseline_value) * 100
        if baseline_value != 0
        else 0.0
    )

    if direction == "lower":
        improvement_value = baseline_value - optimized_value
    elif direction == "higher":
        improvement_value = optimized_value - baseline_value
    else:
        improvement_value = 0.0

    tolerance = 1e-9

    if direction == "informational":
        interpretation = "Informational"
    elif improvement_value > tolerance:
        interpretation = "Improved"
    elif improvement_value < -tolerance:
        interpretation = "Worse"
    else:
        interpretation = "Unchanged"

    return {
        "metric": metric,
        "display_name": display_name,
        "baseline_value": round(baseline_value, 4),
        "optimized_value": round(optimized_value, 4),
        "absolute_change": round(raw_change, 4),
        "percent_change": round(percent_change, 2),
        "direction": direction,
        "improvement_value": round(improvement_value, 4),
        "interpretation": interpretation,
    }


def build_kpi_comparison(
    combined_kpis: pd.DataFrame,
) -> pd.DataFrame:
    baseline = combined_kpis.loc[
        combined_kpis["schedule_type"] == "Baseline"
    ].iloc[0]
    optimized = combined_kpis.loc[
        combined_kpis["schedule_type"] == "Optimized"
    ].iloc[0]

    metric_definitions = [
        ("total_labor_cost", "Total Labour Cost", "lower"),
        ("total_overtime_hours", "Total Overtime Hours", "lower"),
        ("coverage_rate", "Coverage Rate", "higher"),
        ("understaffed_shifts", "Understaffed Shifts", "lower"),
        (
            "average_preference_score",
            "Average Preference Score",
            "higher",
        ),
        (
            "fairness_score",
            "Contract-Group Fairness Score",
            "higher",
        ),
        (
            "full_time_minimum_success_rate",
            "Full-Time Minimum Success Rate",
            "higher",
        ),
        (
            "part_time_minimum_success_rate",
            "Part-Time Minimum Success Rate",
            "higher",
        ),
        ("runtime_seconds", "Runtime Seconds", "informational"),
    ]

    return pd.DataFrame(
        [
            compare_metric(
                metric=metric,
                display_name=display_name,
                baseline_value=float(baseline[metric]),
                optimized_value=float(optimized[metric]),
                direction=direction,
            )
            for metric, display_name, direction in metric_definitions
        ]
    )


def save_outputs(
    combined_kpis: pd.DataFrame,
    kpi_comparison: pd.DataFrame,
    employee_workload: pd.DataFrame,
    workload_summary: pd.DataFrame,
) -> None:
    output_files = {
        "combined schedule KPIs": OUTPUT_DIR / "combined_schedule_kpis.csv",
        "KPI comparison": OUTPUT_DIR / "kpi_comparison.csv",
        "employee workload comparison": (
            OUTPUT_DIR / "workload_comparison_by_employee.csv"
        ),
        "workload summary": OUTPUT_DIR / "workload_summary.csv",
    }

    combined_kpis.to_csv(
        output_files["combined schedule KPIs"], index=False
    )
    kpi_comparison.to_csv(
        output_files["KPI comparison"], index=False
    )
    employee_workload.to_csv(
        output_files["employee workload comparison"], index=False
    )
    workload_summary.to_csv(
        output_files["workload summary"], index=False
    )

    for label, path in output_files.items():
        print(f"Saved {label}: {path}")


def print_summary(
    combined_kpis: pd.DataFrame,
    kpi_comparison: pd.DataFrame,
    workload_summary: pd.DataFrame,
) -> None:
    print("\nCombined Schedule KPIs")
    print("----------------------")
    print(combined_kpis.to_string(index=False))

    print("\nKPI Comparison")
    print("--------------")
    print(kpi_comparison.to_string(index=False))

    print("\nWorkload Summary")
    print("----------------")
    print(workload_summary.to_string(index=False))

    baseline = combined_kpis.loc[
        combined_kpis["schedule_type"] == "Baseline"
    ].iloc[0]
    optimized = combined_kpis.loc[
        combined_kpis["schedule_type"] == "Optimized"
    ].iloc[0]

    cost_saving = (
        baseline["total_labor_cost"]
        - optimized["total_labor_cost"]
    )
    overtime_reduction = (
        baseline["total_overtime_hours"]
        - optimized["total_overtime_hours"]
    )

    print("\nFinal Comparison Highlights")
    print("---------------------------")
    print(f"Labour-cost saving: ${cost_saving:,.2f}")
    print(f"Overtime reduction: {overtime_reduction:.2f} hours")
    print(
        "Part-Time minimum success: "
        f"{baseline['part_time_minimum_success_rate']:.2f}% "
        f"to {optimized['part_time_minimum_success_rate']:.2f}%"
    )
    print(
        "Preference score: "
        f"{baseline['average_preference_score']:.2f} "
        f"to {optimized['average_preference_score']:.2f}"
    )
    print(
        "Contract-group fairness: "
        f"{baseline['fairness_score']:.2f} "
        f"to {optimized['fairness_score']:.2f}"
    )


def main() -> None:
    ensure_output_directory()

    print("Comparing final baseline and optimized schedules...")

    data = load_data()

    employee_workload = build_employee_workload_comparison(
        employees=data["employees"],
        baseline_schedule=data["baseline_schedule"],
        optimized_schedule=data["optimized_schedule"],
    )

    workload_summary = build_workload_summary(
        employee_workload=employee_workload
    )

    combined_kpis = build_combined_kpis(
        baseline_kpis=data["baseline_kpis"],
        optimized_kpis=data["optimized_kpis"],
        workload_summary=workload_summary,
    )

    kpi_comparison = build_kpi_comparison(
        combined_kpis=combined_kpis
    )

    save_outputs(
        combined_kpis=combined_kpis,
        kpi_comparison=kpi_comparison,
        employee_workload=employee_workload,
        workload_summary=workload_summary,
    )

    print_summary(
        combined_kpis=combined_kpis,
        kpi_comparison=kpi_comparison,
        workload_summary=workload_summary,
    )

    print("\nFinal schedule comparison complete.")


if __name__ == "__main__":
    main()
