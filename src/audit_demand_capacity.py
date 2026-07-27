"""
Demand-Capacity Audit
Project: Benchmark-Inspired Multi-Site Workforce Scheduling Optimization System

This script verifies whether staffing demand can support the final
contract-priority scheduling policy.

Final policy:
1. Every Full-Time employee should receive at least 64 hours over two weeks.
2. Every Part-Time employee has a stated minimum target of 38 hours.
3. Because shifts are 8 hours, the operational Part-Time minimum is 40 hours.
4. After both minimums are satisfied, remaining hours are allocated toward
   Full-Time employees, up to an ideal target of 80 hours.
"""

from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SYNTHETIC_DATA_DIR = PROJECT_ROOT / "data" / "synthetic"
OUTPUT_DIR = PROJECT_ROOT / "data" / "output"


FULL_TIME_MIN_TARGET_2W = 64
FULL_TIME_IDEAL_TARGET_2W = 80

# The business target is 38 hours.
# All current shifts are 8 hours, so the smallest feasible workload
# meeting or exceeding 38 hours is 40 hours.
PART_TIME_STATED_MIN_TARGET_2W = 38
PART_TIME_OPERATIONAL_MIN_TARGET_2W = 40


def ensure_output_directory() -> None:
    """Create the output directory if needed."""

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def load_data() -> dict[str, pd.DataFrame]:
    """Load employee and shift tables."""

    return {
        "employees": pd.read_csv(SYNTHETIC_DATA_DIR / "employees.csv"),
        "shifts": pd.read_csv(SYNTHETIC_DATA_DIR / "shifts.csv"),
    }


def calculate_total_required_hours(shifts: pd.DataFrame) -> int:
    """Calculate total required employee-hours."""

    required_hours = (
        shifts["duration_hours"] * shifts["min_staff_required"]
    ).sum()

    return int(required_hours)


def audit_contract_capacity(
    employees: pd.DataFrame,
    shifts: pd.DataFrame,
) -> pd.DataFrame:
    """Compare company-wide demand with final contract targets."""

    total_required_hours = calculate_total_required_hours(shifts)

    full_time_count = int(
        (employees["contract_type"] == "Full-Time").sum()
    )

    part_time_count = int(
        (employees["contract_type"] == "Part-Time").sum()
    )

    full_time_min_total = (
        full_time_count * FULL_TIME_MIN_TARGET_2W
    )

    full_time_ideal_total = (
        full_time_count * FULL_TIME_IDEAL_TARGET_2W
    )

    part_time_stated_min_total = (
        part_time_count * PART_TIME_STATED_MIN_TARGET_2W
    )

    part_time_operational_min_total = (
        part_time_count * PART_TIME_OPERATIONAL_MIN_TARGET_2W
    )

    combined_operational_minimum = (
        full_time_min_total
        + part_time_operational_min_total
    )

    full_time_ideal_plus_part_time_min = (
        full_time_ideal_total
        + part_time_operational_min_total
    )

    hours_remaining_after_all_minimums = (
        total_required_hours
        - combined_operational_minimum
    )

    hours_remaining_after_all_full_time_ideal = (
        total_required_hours
        - full_time_ideal_plus_part_time_min
    )

    if total_required_hours < combined_operational_minimum:
        demand_status = (
            "FAIL: Not enough demand to satisfy all contract minimums"
        )
    elif total_required_hours < full_time_ideal_plus_part_time_min:
        demand_status = (
            "PASS: All contract minimums are feasible; "
            "remaining hours should be allocated toward Full-Time ideal targets"
        )
    else:
        demand_status = (
            "PASS: Enough demand for all minimums and all Full-Time ideal targets"
        )

    records = [
        {
            "metric": "total_required_hours",
            "value": total_required_hours,
        },
        {
            "metric": "full_time_employee_count",
            "value": full_time_count,
        },
        {
            "metric": "part_time_employee_count",
            "value": part_time_count,
        },
        {
            "metric": "full_time_min_target_per_employee",
            "value": FULL_TIME_MIN_TARGET_2W,
        },
        {
            "metric": "full_time_ideal_target_per_employee",
            "value": FULL_TIME_IDEAL_TARGET_2W,
        },
        {
            "metric": "part_time_stated_min_per_employee",
            "value": PART_TIME_STATED_MIN_TARGET_2W,
        },
        {
            "metric": "part_time_operational_min_per_employee",
            "value": PART_TIME_OPERATIONAL_MIN_TARGET_2W,
        },
        {
            "metric": "full_time_min_target_total_hours",
            "value": full_time_min_total,
        },
        {
            "metric": "full_time_ideal_target_total_hours",
            "value": full_time_ideal_total,
        },
        {
            "metric": "part_time_stated_min_total_hours",
            "value": part_time_stated_min_total,
        },
        {
            "metric": "part_time_operational_min_total_hours",
            "value": part_time_operational_min_total,
        },
        {
            "metric": "combined_operational_minimum_hours",
            "value": combined_operational_minimum,
        },
        {
            "metric": "hours_remaining_after_all_minimums",
            "value": hours_remaining_after_all_minimums,
        },
        {
            "metric": "full_time_ideal_plus_part_time_min_hours",
            "value": full_time_ideal_plus_part_time_min,
        },
        {
            "metric": "hours_remaining_after_all_full_time_ideal",
            "value": hours_remaining_after_all_full_time_ideal,
        },
        {
            "metric": "demand_status",
            "value": demand_status,
        },
    ]

    return pd.DataFrame(records)


def audit_by_role(
    employees: pd.DataFrame,
    shifts: pd.DataFrame,
) -> pd.DataFrame:
    """Check contract minimum feasibility separately for each role."""

    required_hours_by_role = (
        shifts.assign(
            total_required_hours=(
                shifts["duration_hours"]
                * shifts["min_staff_required"]
            )
        )
        .groupby("required_role")
        .agg(
            total_required_hours=(
                "total_required_hours",
                "sum",
            )
        )
        .reset_index()
        .rename(columns={"required_role": "primary_role"})
    )

    employee_counts = (
        employees.groupby(
            ["primary_role", "contract_type"]
        )
        .agg(employee_count=("employee_id", "count"))
        .reset_index()
    )

    role_summary = employee_counts.pivot_table(
        index="primary_role",
        columns="contract_type",
        values="employee_count",
        fill_value=0,
    ).reset_index()

    if "Full-Time" not in role_summary.columns:
        role_summary["Full-Time"] = 0

    if "Part-Time" not in role_summary.columns:
        role_summary["Part-Time"] = 0

    role_summary["full_time_min_target_hours"] = (
        role_summary["Full-Time"]
        * FULL_TIME_MIN_TARGET_2W
    )

    role_summary["full_time_ideal_target_hours"] = (
        role_summary["Full-Time"]
        * FULL_TIME_IDEAL_TARGET_2W
    )

    role_summary["part_time_stated_min_hours"] = (
        role_summary["Part-Time"]
        * PART_TIME_STATED_MIN_TARGET_2W
    )

    role_summary["part_time_operational_min_hours"] = (
        role_summary["Part-Time"]
        * PART_TIME_OPERATIONAL_MIN_TARGET_2W
    )

    role_summary["combined_operational_minimum_hours"] = (
        role_summary["full_time_min_target_hours"]
        + role_summary["part_time_operational_min_hours"]
    )

    role_summary["full_time_ideal_plus_part_time_min_hours"] = (
        role_summary["full_time_ideal_target_hours"]
        + role_summary["part_time_operational_min_hours"]
    )

    role_summary = role_summary.merge(
        required_hours_by_role,
        on="primary_role",
        how="left",
    )

    role_summary["total_required_hours"] = (
        role_summary["total_required_hours"].fillna(0)
    )

    role_summary["buffer_after_all_minimums"] = (
        role_summary["total_required_hours"]
        - role_summary["combined_operational_minimum_hours"]
    )

    role_summary["buffer_after_full_time_ideal"] = (
        role_summary["total_required_hours"]
        - role_summary[
            "full_time_ideal_plus_part_time_min_hours"
        ]
    )

    role_summary["minimum_target_status"] = (
        role_summary["buffer_after_all_minimums"].apply(
            lambda value: (
                "PASS"
                if value >= 0
                else "FAIL"
            )
        )
    )

    return role_summary


def validate_audit_results(
    contract_audit: pd.DataFrame,
    role_audit: pd.DataFrame,
) -> None:
    """Stop the pipeline if contract minimums are not feasible."""

    company_minimum_row = contract_audit.loc[
        contract_audit["metric"]
        == "hours_remaining_after_all_minimums",
        "value",
    ]

    if company_minimum_row.empty:
        raise ValueError(
            "Company-wide minimum feasibility result is missing."
        )

    company_buffer = int(company_minimum_row.iloc[0])

    if company_buffer < 0:
        raise ValueError(
            "Company-wide demand is below the combined contract minimum."
        )

    failed_roles = role_audit.loc[
        role_audit["minimum_target_status"] == "FAIL"
    ]

    if not failed_roles.empty:
        failed_role_names = failed_roles[
            "primary_role"
        ].tolist()

        raise ValueError(
            "Contract minimum demand is infeasible for roles: "
            f"{failed_role_names}"
        )

    print("\nFINAL AUDIT RESULT")
    print("------------------")
    print("PASS: Company-wide contract minimum demand is feasible")
    print("PASS: Every role has enough demand for FT and PT minimums")
    print(
        f"PASS: {company_buffer} hours remain for "
        "Full-Time ideal-target allocation"
    )


def save_outputs(
    contract_audit: pd.DataFrame,
    role_audit: pd.DataFrame,
) -> None:
    """Save audit outputs."""

    contract_path = (
        OUTPUT_DIR / "demand_capacity_contract_audit.csv"
    )

    role_path = (
        OUTPUT_DIR / "demand_capacity_role_audit.csv"
    )

    contract_audit.to_csv(contract_path, index=False)
    role_audit.to_csv(role_path, index=False)

    print(f"Saved contract audit: {contract_path}")
    print(f"Saved role audit: {role_path}")


def print_summary(
    contract_audit: pd.DataFrame,
    role_audit: pd.DataFrame,
) -> None:
    """Print audit tables."""

    print("\nDemand-Capacity Contract Audit")
    print("------------------------------")
    print(contract_audit.to_string(index=False))

    print("\nDemand-Capacity Role Audit")
    print("--------------------------")
    print(role_audit.to_string(index=False))


def main() -> None:
    """Run final demand-capacity audit."""

    ensure_output_directory()

    print("Running final demand-capacity audit...")

    data = load_data()

    contract_audit = audit_contract_capacity(
        employees=data["employees"],
        shifts=data["shifts"],
    )

    role_audit = audit_by_role(
        employees=data["employees"],
        shifts=data["shifts"],
    )

    save_outputs(
        contract_audit=contract_audit,
        role_audit=role_audit,
    )

    print_summary(
        contract_audit=contract_audit,
        role_audit=role_audit,
    )

    validate_audit_results(
        contract_audit=contract_audit,
        role_audit=role_audit,
    )

    print("\nDemand-capacity audit complete.")


if __name__ == "__main__":
    main()