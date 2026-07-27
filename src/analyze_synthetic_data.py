"""
Exploratory Data Analysis
Project: Benchmark-Inspired Multi-Site Workforce Scheduling Optimization System

This script analyzes the generated synthetic workforce scheduling dataset.

Outputs:
- Console summary
- data/output/eda_summary_tables.xlsx
- images/eda/*.png
"""

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SYNTHETIC_DATA_DIR = PROJECT_ROOT / "data" / "synthetic"
OUTPUT_DIR = PROJECT_ROOT / "data" / "output"
IMAGE_DIR = PROJECT_ROOT / "images" / "eda"


def ensure_directories() -> None:
    """Create output folders if they do not exist."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    IMAGE_DIR.mkdir(parents=True, exist_ok=True)


def load_data() -> dict[str, pd.DataFrame]:
    """Load all synthetic dataset files."""

    data = {
        "employees": pd.read_csv(SYNTHETIC_DATA_DIR / "employees.csv"),
        "sites": pd.read_csv(SYNTHETIC_DATA_DIR / "sites.csv"),
        "shifts": pd.read_csv(SYNTHETIC_DATA_DIR / "shifts.csv"),
        "availability": pd.read_csv(SYNTHETIC_DATA_DIR / "availability.csv"),
        "preferences": pd.read_csv(SYNTHETIC_DATA_DIR / "preferences.csv"),
        "historical_workload": pd.read_csv(SYNTHETIC_DATA_DIR / "historical_workload.csv"),
    }

    return data


def save_bar_chart(series: pd.Series, title: str, xlabel: str, ylabel: str, filename: str) -> None:
    """Save a simple bar chart."""

    plt.figure(figsize=(9, 5))
    series.plot(kind="bar")
    plt.title(title)
    plt.xlabel(xlabel)
    plt.ylabel(ylabel)
    plt.xticks(rotation=30, ha="right")
    plt.tight_layout()

    output_path = IMAGE_DIR / filename
    plt.savefig(output_path, dpi=300)
    plt.close()

    print(f"Saved chart: {output_path}")


def analyze_employees(employees: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Analyze employee distribution, roles, wages, and contracts."""

    employees_by_role = employees["primary_role"].value_counts().reset_index()
    employees_by_role.columns = ["primary_role", "employee_count"]

    employees_by_contract = employees["contract_type"].value_counts().reset_index()
    employees_by_contract.columns = ["contract_type", "employee_count"]

    wage_by_role = (
        employees.groupby("primary_role")
        .agg(
            employee_count=("employee_id", "count"),
            average_base_hourly_rate=("base_hourly_rate", "mean"),
            min_base_hourly_rate=("base_hourly_rate", "min"),
            max_base_hourly_rate=("base_hourly_rate", "max"),
        )
        .round(2)
        .reset_index()
    )

    seniority_distribution = employees["seniority_level"].value_counts().reset_index()
    seniority_distribution.columns = ["seniority_level", "employee_count"]

    return {
        "employees_by_role": employees_by_role,
        "employees_by_contract": employees_by_contract,
        "wage_by_role": wage_by_role,
        "seniority_distribution": seniority_distribution,
    }


def analyze_shifts(shifts: pd.DataFrame, sites: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Analyze shifts, demand by site, demand by day, and shift types."""

    shifts_with_sites = shifts.merge(sites, on="site_id", how="left")

    shifts_by_site = (
        shifts_with_sites.groupby(["site_id", "site_name", "site_type"])
        .agg(
            total_shifts=("shift_id", "count"),
            total_required_staff=("min_staff_required", "sum"),
            average_staff_per_shift=("min_staff_required", "mean"),
        )
        .round(2)
        .reset_index()
    )

    shifts_by_day = (
        shifts.groupby("day_of_week")
        .agg(
            total_shifts=("shift_id", "count"),
            total_required_staff=("min_staff_required", "sum"),
        )
        .reset_index()
    )

    day_order = [
        "Monday", "Tuesday", "Wednesday", "Thursday",
        "Friday", "Saturday", "Sunday"
    ]

    shifts_by_day["day_of_week"] = pd.Categorical(
        shifts_by_day["day_of_week"],
        categories=day_order,
        ordered=True,
    )

    shifts_by_day = shifts_by_day.sort_values("day_of_week")

    shifts_by_type = (
        shifts.groupby("shift_type")
        .agg(
            total_shifts=("shift_id", "count"),
            total_required_staff=("min_staff_required", "sum"),
        )
        .reset_index()
    )

    demand_priority_summary = shifts["demand_priority"].value_counts().reset_index()
    demand_priority_summary.columns = ["demand_priority", "shift_count"]

    return {
        "shifts_by_site": shifts_by_site,
        "shifts_by_day": shifts_by_day,
        "shifts_by_type": shifts_by_type,
        "demand_priority_summary": demand_priority_summary,
    }


def analyze_availability(
    employees: pd.DataFrame,
    shifts: pd.DataFrame,
    availability: pd.DataFrame,
) -> dict[str, pd.DataFrame]:
    """Analyze availability patterns."""

    availability_full = (
        availability
        .merge(employees[["employee_id", "primary_role", "contract_type"]], on="employee_id")
        .merge(shifts[["shift_id", "site_id", "day_of_week", "shift_type"]], on="shift_id")
    )

    availability_by_role = (
        availability_full.groupby("primary_role")
        .agg(availability_rate=("is_available", "mean"))
        .mul(100)
        .round(2)
        .reset_index()
    )

    availability_by_shift_type = (
        availability_full.groupby("shift_type")
        .agg(availability_rate=("is_available", "mean"))
        .mul(100)
        .round(2)
        .reset_index()
    )

    availability_by_day = (
        availability_full.groupby("day_of_week")
        .agg(availability_rate=("is_available", "mean"))
        .mul(100)
        .round(2)
        .reset_index()
    )

    day_order = [
        "Monday", "Tuesday", "Wednesday", "Thursday",
        "Friday", "Saturday", "Sunday"
    ]

    availability_by_day["day_of_week"] = pd.Categorical(
        availability_by_day["day_of_week"],
        categories=day_order,
        ordered=True,
    )

    availability_by_day = availability_by_day.sort_values("day_of_week")

    unavailable_reasons = (
        availability_full.loc[availability_full["is_available"] == 0, "availability_reason"]
        .value_counts()
        .reset_index()
    )
    unavailable_reasons.columns = ["availability_reason", "record_count"]

    return {
        "availability_by_role": availability_by_role,
        "availability_by_shift_type": availability_by_shift_type,
        "availability_by_day": availability_by_day,
        "unavailable_reasons": unavailable_reasons,
    }

def analyze_skills(employees: pd.DataFrame, shifts: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Analyze employee skill supply versus shift skill demand."""

    employee_skill_records = []

    for _, employee in employees.iterrows():
        skills = str(employee["skills"]).split("|")

        for skill in skills:
            employee_skill_records.append(
                {
                    "employee_id": employee["employee_id"],
                    "primary_role": employee["primary_role"],
                    "skill": skill,
                }
            )

    employee_skills = pd.DataFrame(employee_skill_records)

    skill_supply = (
        employee_skills.groupby("skill")
        .agg(employee_count=("employee_id", "nunique"))
        .reset_index()
        .sort_values("employee_count", ascending=False)
    )

    skill_demand = (
        shifts.groupby("required_skill")
        .agg(
            total_shifts=("shift_id", "count"),
            total_required_staff=("min_staff_required", "sum"),
        )
        .reset_index()
        .rename(columns={"required_skill": "skill"})
        .sort_values("total_required_staff", ascending=False)
    )

    skill_supply_vs_demand = skill_demand.merge(
        skill_supply,
        on="skill",
        how="left",
    )

    skill_supply_vs_demand["employee_count"] = (
        skill_supply_vs_demand["employee_count"].fillna(0).astype(int)
    )

    skill_supply_vs_demand["demand_per_available_employee"] = (
        skill_supply_vs_demand["total_required_staff"]
        / skill_supply_vs_demand["employee_count"].replace(0, pd.NA)
    ).round(2)

    return {
        "skill_supply": skill_supply,
        "skill_demand": skill_demand,
        "skill_supply_vs_demand": skill_supply_vs_demand,
    }

def analyze_preferences(
    employees: pd.DataFrame,
    shifts: pd.DataFrame,
    preferences: pd.DataFrame,
) -> dict[str, pd.DataFrame]:
    """Analyze employee preference patterns."""

    preferences_full = (
        preferences
        .merge(employees[["employee_id", "primary_role", "contract_type"]], on="employee_id")
        .merge(shifts[["shift_id", "site_id", "day_of_week", "shift_type"]], on="shift_id")
    )

    preference_by_role = (
        preferences_full.groupby("primary_role")
        .agg(average_preference_score=("preference_score", "mean"))
        .round(2)
        .reset_index()
    )

    preference_by_shift_type = (
        preferences_full.groupby("shift_type")
        .agg(average_preference_score=("preference_score", "mean"))
        .round(2)
        .reset_index()
    )

    preference_type_summary = preferences_full["preference_type"].value_counts().reset_index()
    preference_type_summary.columns = ["preference_type", "record_count"]

    return {
        "preference_by_role": preference_by_role,
        "preference_by_shift_type": preference_by_shift_type,
        "preference_type_summary": preference_type_summary,
    }


def analyze_workload(historical_workload: pd.DataFrame, employees: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Analyze previous week workload patterns."""

    workload_full = historical_workload.merge(
        employees[["employee_id", "primary_role", "contract_type"]],
        on="employee_id",
        how="left",
    )

    workload_by_role = (
        workload_full.groupby("primary_role")
        .agg(
            average_previous_week_hours=("previous_week_hours", "mean"),
            average_previous_week_night_shifts=("previous_week_night_shifts", "mean"),
            average_previous_week_weekend_shifts=("previous_week_weekend_shifts", "mean"),
            average_previous_week_overtime_hours=("previous_week_overtime_hours", "mean"),
        )
        .round(2)
        .reset_index()
    )

    workload_by_contract = (
        workload_full.groupby("contract_type")
        .agg(
            average_previous_week_hours=("previous_week_hours", "mean"),
            average_previous_week_overtime_hours=("previous_week_overtime_hours", "mean"),
        )
        .round(2)
        .reset_index()
    )

    return {
        "workload_by_role": workload_by_role,
        "workload_by_contract": workload_by_contract,
    }


def save_summary_tables(summary_tables: dict[str, pd.DataFrame]) -> None:
    """Save all EDA summary tables into one Excel workbook."""

    output_path = OUTPUT_DIR / "eda_summary_tables.xlsx"

    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
        for sheet_name, table in summary_tables.items():
            clean_sheet_name = sheet_name[:31]
            table.to_excel(writer, sheet_name=clean_sheet_name, index=False)

    print(f"Saved EDA summary workbook: {output_path}")


def create_charts(summary_tables: dict[str, pd.DataFrame]) -> None:
    """Create selected EDA charts."""

    employees_by_role = summary_tables["employees_by_role"].set_index("primary_role")["employee_count"]
    save_bar_chart(
        employees_by_role,
        "Employees by Role",
        "Role",
        "Employee Count",
        "employees_by_role.png",
    )

    shifts_by_site = summary_tables["shifts_by_site"].set_index("site_name")["total_required_staff"]
    save_bar_chart(
        shifts_by_site,
        "Total Required Staff by Site",
        "Site",
        "Required Staff Assignments",
        "required_staff_by_site.png",
    )

    shifts_by_type = summary_tables["shifts_by_type"].set_index("shift_type")["total_required_staff"]
    save_bar_chart(
        shifts_by_type,
        "Total Required Staff by Shift Type",
        "Shift Type",
        "Required Staff Assignments",
        "required_staff_by_shift_type.png",
    )

    availability_by_shift_type = summary_tables["availability_by_shift_type"].set_index("shift_type")["availability_rate"]
    save_bar_chart(
        availability_by_shift_type,
        "Availability Rate by Shift Type",
        "Shift Type",
        "Availability Rate (%)",
        "availability_by_shift_type.png",
    )

    preference_by_shift_type = summary_tables["preference_by_shift_type"].set_index("shift_type")["average_preference_score"]
    save_bar_chart(
        preference_by_shift_type,
        "Average Preference Score by Shift Type",
        "Shift Type",
        "Average Preference Score",
        "preference_by_shift_type.png",
    )

    skill_supply = summary_tables["skill_supply"].set_index("skill")["employee_count"]
    save_bar_chart(
        skill_supply,
        "Employee Skill Supply",
        "Skill",
        "Employee Count",
        "employee_skill_supply.png",
    )

    skill_demand = summary_tables["skill_demand"].set_index("skill")["total_required_staff"]
    save_bar_chart(
        skill_demand,
        "Required Staff Demand by Skill",
        "Skill",
        "Required Staff Assignments",
        "required_staff_by_skill.png",
    )
    skill_supply_vs_demand = summary_tables["skill_supply_vs_demand"].set_index("skill")["demand_per_available_employee"]
    save_bar_chart(
        skill_supply_vs_demand,
        "Skill Supply vs. Demand",
        "Skill",
        "Demand per Available Employee",
        "skill_supply_vs_demand.png",
    )


def print_key_findings(summary_tables: dict[str, pd.DataFrame]) -> None:
    """Print key EDA findings to the terminal."""

    print("\nKey EDA Findings")
    print("----------------")

    total_required_staff = summary_tables["shifts_by_site"]["total_required_staff"].sum()
    highest_demand_site = summary_tables["shifts_by_site"].sort_values(
        "total_required_staff",
        ascending=False,
    ).iloc[0]

    lowest_availability_shift = summary_tables["availability_by_shift_type"].sort_values(
        "availability_rate",
        ascending=True,
    ).iloc[0]

    lowest_preference_shift = summary_tables["preference_by_shift_type"].sort_values(
        "average_preference_score",
        ascending=True,
    ).iloc[0]
    highest_skill_pressure = summary_tables["skill_supply_vs_demand"].sort_values(
        "demand_per_available_employee",
        ascending=False,
    ).iloc[0]

    print(f"Total required staff assignments across all shifts: {total_required_staff}")
    print(
        "Highest demand site: "
        f"{highest_demand_site['site_name']} "
        f"({highest_demand_site['total_required_staff']} required staff assignments)"
    )
    print(
        "Lowest availability shift type: "
        f"{lowest_availability_shift['shift_type']} "
        f"({lowest_availability_shift['availability_rate']}%)"
    )
    print(
        "Lowest preference shift type: "
        f"{lowest_preference_shift['shift_type']} "
        f"(average score {lowest_preference_shift['average_preference_score']})"
    )
    print(
        "Highest skill pressure: "
        f"{highest_skill_pressure['skill']} "
        f"({highest_skill_pressure['demand_per_available_employee']} required assignments per qualified employee)"
    )

def main() -> None:
    """Run the full EDA process."""

    ensure_directories()
    data = load_data()

    employees = data["employees"]
    sites = data["sites"]
    shifts = data["shifts"]
    availability = data["availability"]
    preferences = data["preferences"]
    historical_workload = data["historical_workload"]

    summary_tables = {}

    summary_tables.update(analyze_employees(employees))
    summary_tables.update(analyze_shifts(shifts, sites))
    summary_tables.update(analyze_availability(employees, shifts, availability))
    summary_tables.update(analyze_skills(employees, shifts))
    summary_tables.update(analyze_preferences(employees, shifts, preferences))
    summary_tables.update(analyze_workload(historical_workload, employees))

    save_summary_tables(summary_tables)
    create_charts(summary_tables)
    print_key_findings(summary_tables)

    print("\nEDA complete.")


if __name__ == "__main__":
    main()