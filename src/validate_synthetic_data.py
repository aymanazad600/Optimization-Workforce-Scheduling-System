"""
Synthetic Data Validation
Project: Benchmark-Inspired Multi-Site Workforce Scheduling Optimization System

This script validates the generated synthetic workforce scheduling dataset.

It checks:
- Required files exist
- Required columns exist
- Row counts are reasonable
- IDs are unique where needed
- Foreign key relationships are valid
- Availability and preference records match employee-shift combinations
- Staffing demand is feasible at a basic level
"""

from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SYNTHETIC_DATA_DIR = PROJECT_ROOT / "data" / "synthetic"


REQUIRED_FILES = {
    "employees": "employees.csv",
    "sites": "sites.csv",
    "shifts": "shifts.csv",
    "availability": "availability.csv",
    "preferences": "preferences.csv",
    "historical_workload": "historical_workload.csv",
}


REQUIRED_COLUMNS = {
    "employees": [
        "employee_id",
        "employee_name",
        "contract_type",
        "primary_role",
        "skills",
        "base_hourly_rate",
        "overtime_hourly_rate",
        "min_weekly_hours",
        "max_weekly_hours",
        "max_overtime_hours",
        "seniority_level",
        "preferred_site_id",
    ],
    "sites": [
        "site_id",
        "site_name",
        "site_type",
        "location",
        "operating_hours",
        "risk_level",
        "weekend_demand_level",
    ],
    "shifts": [
        "shift_id",
        "site_id",
        "date",
        "day_of_week",
        "shift_type",
        "start_time",
        "end_time",
        "duration_hours",
        "required_role",
        "required_skill",
        "min_staff_required",
        "demand_priority",
    ],
    "availability": [
        "employee_id",
        "shift_id",
        "is_available",
        "availability_reason",
    ],
    "preferences": [
        "employee_id",
        "shift_id",
        "preference_score",
        "preference_type",
    ],
    "historical_workload": [
        "employee_id",
        "previous_week_hours",
        "previous_week_night_shifts",
        "previous_week_weekend_shifts",
        "previous_week_overtime_hours",
    ],
}


def load_dataframes() -> dict[str, pd.DataFrame]:
    """Load all required CSV files into DataFrames."""

    dataframes = {}

    for table_name, filename in REQUIRED_FILES.items():
        file_path = SYNTHETIC_DATA_DIR / filename

        if not file_path.exists():
            raise FileNotFoundError(f"Missing required file: {file_path}")

        dataframes[table_name] = pd.read_csv(file_path)

    return dataframes


def validate_required_columns(dataframes: dict[str, pd.DataFrame]) -> None:
    """Check that each table has all required columns."""

    print("\nChecking required columns...")

    for table_name, required_columns in REQUIRED_COLUMNS.items():
        df = dataframes[table_name]
        missing_columns = [column for column in required_columns if column not in df.columns]

        if missing_columns:
            raise ValueError(
                f"{table_name} is missing required columns: {missing_columns}"
            )

        print(f"PASS: {table_name} has all required columns")


def validate_unique_ids(dataframes: dict[str, pd.DataFrame]) -> None:
    """Check uniqueness of primary ID columns."""

    print("\nChecking unique IDs...")

    unique_checks = {
        "employees": "employee_id",
        "sites": "site_id",
        "shifts": "shift_id",
    }

    for table_name, id_column in unique_checks.items():
        df = dataframes[table_name]
        duplicate_count = df[id_column].duplicated().sum()

        if duplicate_count > 0:
            raise ValueError(
                f"{table_name} has {duplicate_count} duplicate values in {id_column}"
            )

        print(f"PASS: {table_name}.{id_column} is unique")


def validate_foreign_keys(dataframes: dict[str, pd.DataFrame]) -> None:
    """Check that foreign keys reference valid IDs."""

    print("\nChecking foreign key relationships...")

    employees = dataframes["employees"]
    sites = dataframes["sites"]
    shifts = dataframes["shifts"]
    availability = dataframes["availability"]
    preferences = dataframes["preferences"]
    historical_workload = dataframes["historical_workload"]

    employee_ids = set(employees["employee_id"])
    site_ids = set(sites["site_id"])
    shift_ids = set(shifts["shift_id"])

    invalid_employee_sites = set(employees["preferred_site_id"]) - site_ids
    if invalid_employee_sites:
        raise ValueError(f"Employees reference invalid preferred sites: {invalid_employee_sites}")

    invalid_shift_sites = set(shifts["site_id"]) - site_ids
    if invalid_shift_sites:
        raise ValueError(f"Shifts reference invalid sites: {invalid_shift_sites}")

    invalid_availability_employees = set(availability["employee_id"]) - employee_ids
    if invalid_availability_employees:
        raise ValueError(f"Availability references invalid employees: {invalid_availability_employees}")

    invalid_availability_shifts = set(availability["shift_id"]) - shift_ids
    if invalid_availability_shifts:
        raise ValueError(f"Availability references invalid shifts: {invalid_availability_shifts}")

    invalid_preference_employees = set(preferences["employee_id"]) - employee_ids
    if invalid_preference_employees:
        raise ValueError(f"Preferences reference invalid employees: {invalid_preference_employees}")

    invalid_preference_shifts = set(preferences["shift_id"]) - shift_ids
    if invalid_preference_shifts:
        raise ValueError(f"Preferences reference invalid shifts: {invalid_preference_shifts}")

    invalid_workload_employees = set(historical_workload["employee_id"]) - employee_ids
    if invalid_workload_employees:
        raise ValueError(f"Historical workload references invalid employees: {invalid_workload_employees}")

    print("PASS: All foreign key relationships are valid")


def validate_employee_shift_pair_coverage(dataframes: dict[str, pd.DataFrame]) -> None:
    """Check that availability and preference tables cover every employee-shift pair."""

    print("\nChecking employee-shift pair coverage...")

    employees = dataframes["employees"]
    shifts = dataframes["shifts"]
    availability = dataframes["availability"]
    preferences = dataframes["preferences"]

    expected_pairs = len(employees) * len(shifts)

    if len(availability) != expected_pairs:
        raise ValueError(
            f"Availability row count should be {expected_pairs}, but found {len(availability)}"
        )

    if len(preferences) != expected_pairs:
        raise ValueError(
            f"Preferences row count should be {expected_pairs}, but found {len(preferences)}"
        )

    duplicate_availability_pairs = availability[["employee_id", "shift_id"]].duplicated().sum()
    duplicate_preference_pairs = preferences[["employee_id", "shift_id"]].duplicated().sum()

    if duplicate_availability_pairs > 0:
        raise ValueError(f"Availability has {duplicate_availability_pairs} duplicate employee-shift pairs")

    if duplicate_preference_pairs > 0:
        raise ValueError(f"Preferences has {duplicate_preference_pairs} duplicate employee-shift pairs")

    print(f"PASS: Availability covers all {expected_pairs} employee-shift pairs")
    print(f"PASS: Preferences covers all {expected_pairs} employee-shift pairs")


def validate_value_ranges(dataframes: dict[str, pd.DataFrame]) -> None:
    """Check basic value ranges."""

    print("\nChecking value ranges...")

    employees = dataframes["employees"]
    shifts = dataframes["shifts"]
    availability = dataframes["availability"]
    preferences = dataframes["preferences"]

    if (employees["base_hourly_rate"] <= 0).any():
        raise ValueError("Some employees have non-positive base hourly rates")

    if (employees["overtime_hourly_rate"] < employees["base_hourly_rate"]).any():
        raise ValueError("Some employees have overtime rates below base hourly rates")

    if (employees["max_weekly_hours"] < employees["min_weekly_hours"]).any():
        raise ValueError("Some employees have max weekly hours below min weekly hours")

    if (shifts["duration_hours"] <= 0).any():
        raise ValueError("Some shifts have non-positive duration")

    if (shifts["min_staff_required"] <= 0).any():
        raise ValueError("Some shifts have non-positive staffing requirement")

    if not set(availability["is_available"]).issubset({0, 1}):
        raise ValueError("Availability values must be only 0 or 1")

    if preferences["preference_score"].min() < 1 or preferences["preference_score"].max() > 5:
        raise ValueError("Preference scores must be between 1 and 5")

    print("PASS: Employee wage/hour values are valid")
    print("PASS: Shift duration and staffing demand values are valid")
    print("PASS: Availability values are valid")
    print("PASS: Preference scores are valid")


def validate_basic_staffing_feasibility(dataframes: dict[str, pd.DataFrame]) -> None:
    """
    Check whether each shift has at least one available and qualified employee pool.

    This does not guarantee full optimization feasibility, but it catches obvious impossible shifts.
    """

    print("\nChecking basic staffing feasibility...")

    employees = dataframes["employees"]
    shifts = dataframes["shifts"]
    availability = dataframes["availability"]

    impossible_shifts = []

    for _, shift in shifts.iterrows():
        shift_id = shift["shift_id"]
        required_role = shift["required_role"]
        required_skill = shift["required_skill"]

        available_employee_ids = set(
            availability.loc[
                (availability["shift_id"] == shift_id)
                & (availability["is_available"] == 1),
                "employee_id",
            ]
        )

        available_employees = employees[
            employees["employee_id"].isin(available_employee_ids)
        ]

        qualified_available_employees = available_employees[
            (available_employees["primary_role"] == required_role)
            & (available_employees["skills"].str.contains(required_skill, regex=False))
        ]

        if len(qualified_available_employees) < shift["min_staff_required"]:
            impossible_shifts.append(
                {
                    "shift_id": shift_id,
                    "required_role": required_role,
                    "required_skill": required_skill,
                    "required_staff": shift["min_staff_required"],
                    "available_qualified_staff": len(qualified_available_employees),
                }
            )

    if impossible_shifts:
        impossible_df = pd.DataFrame(impossible_shifts)
        print("WARNING: Some shifts may be difficult or impossible to cover.")
        print(impossible_df.head(10).to_string(index=False))
        print(f"Total potentially difficult/impossible shifts: {len(impossible_df)}")
    else:
        print("PASS: Every shift has enough available and qualified employees at the basic shift level")


def print_summary(dataframes: dict[str, pd.DataFrame]) -> None:
    """Print a simple dataset summary."""

    employees = dataframes["employees"]
    sites = dataframes["sites"]
    shifts = dataframes["shifts"]
    availability = dataframes["availability"]
    preferences = dataframes["preferences"]
    historical_workload = dataframes["historical_workload"]

    print("\nDataset Summary")
    print("---------------")
    print(f"Employees: {len(employees)}")
    print(f"Sites: {len(sites)}")
    print(f"Shifts: {len(shifts)}")
    print(f"Availability records: {len(availability)}")
    print(f"Preference records: {len(preferences)}")
    print(f"Historical workload records: {len(historical_workload)}")

    print("\nEmployees by role:")
    print(employees["primary_role"].value_counts().to_string())

    print("\nShifts by site:")
    print(shifts["site_id"].value_counts().to_string())

    print("\nShifts by type:")
    print(shifts["shift_type"].value_counts().to_string())

    print("\nAverage availability rate:")
    print(f"{availability['is_available'].mean() * 100:.2f}%")

    print("\nAverage preference score:")
    print(f"{preferences['preference_score'].mean():.2f}")


def main() -> None:
    """Run all validation checks."""

    print("Validating synthetic workforce scheduling dataset...")

    dataframes = load_dataframes()

    validate_required_columns(dataframes)
    validate_unique_ids(dataframes)
    validate_foreign_keys(dataframes)
    validate_employee_shift_pair_coverage(dataframes)
    validate_value_ranges(dataframes)
    validate_basic_staffing_feasibility(dataframes)
    print_summary(dataframes)

    print("\nValidation process complete.")


if __name__ == "__main__":
    main()