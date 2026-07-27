"""
Synthetic Data Generator
Project: Benchmark-Inspired Multi-Site Workforce Scheduling Optimization System

This script creates a realistic synthetic workforce scheduling dataset.

Generated files:
- data/synthetic/employees.csv
- data/synthetic/sites.csv
- data/synthetic/shifts.csv
- data/synthetic/availability.csv
- data/synthetic/preferences.csv
- data/synthetic/historical_workload.csv
"""

from pathlib import Path
from datetime import datetime, timedelta
import random

import numpy as np
import pandas as pd


# -----------------------------
# Configuration
# -----------------------------

RANDOM_SEED = 42

NUM_EMPLOYEES = 60
PLANNING_DAYS = 14
START_DATE = datetime(2026, 8, 3)  # Monday

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SYNTHETIC_DATA_DIR = PROJECT_ROOT / "data" / "synthetic"

random.seed(RANDOM_SEED)
np.random.seed(RANDOM_SEED)


# -----------------------------
# Helper functions
# -----------------------------

def ensure_directories() -> None:
    """Create required data directories if they do not already exist."""
    SYNTHETIC_DATA_DIR.mkdir(parents=True, exist_ok=True)


def choose_weighted(options, probabilities):
    """Choose one item from a list using probability weights."""
    return np.random.choice(options, p=probabilities)


def format_skills(skills_list):
    """Convert a list of skills into a clean string format."""
    return "|".join(skills_list)


# -----------------------------
# Generate sites
# -----------------------------

def generate_sites() -> pd.DataFrame:
    """Generate company sites where employees may be scheduled."""

    sites = [
        {
            "site_id": "SITE_001",
            "site_name": "Downtown Security Tower",
            "site_type": "Security",
            "location": "Downtown",
            "operating_hours": "24/7",
            "risk_level": "High",
            "weekend_demand_level": "High",
        },
        {
            "site_id": "SITE_002",
            "site_name": "Harbour Retail Center",
            "site_type": "Retail",
            "location": "Harbour District",
            "operating_hours": "08:00-22:00",
            "risk_level": "Medium",
            "weekend_demand_level": "High",
        },
        {
            "site_id": "SITE_003",
            "site_name": "Northside Warehouse",
            "site_type": "Warehouse",
            "location": "Northside Industrial Park",
            "operating_hours": "06:00-22:00",
            "risk_level": "Medium",
            "weekend_demand_level": "Medium",
        },
        {
            "site_id": "SITE_004",
            "site_name": "Campus Facility Services",
            "site_type": "Facility",
            "location": "Campus Area",
            "operating_hours": "07:00-23:00",
            "risk_level": "Low",
            "weekend_demand_level": "Low",
        },
    ]

    return pd.DataFrame(sites)


# -----------------------------
# Generate employees
# -----------------------------

def generate_employees(sites_df: pd.DataFrame) -> pd.DataFrame:
    """Generate employee information including roles, wages, skills, and weekly limits."""

    first_names = [
        "Alex", "Jordan", "Taylor", "Morgan", "Casey", "Riley", "Jamie", "Avery",
        "Cameron", "Drew", "Sam", "Quinn", "Robin", "Parker", "Skyler", "Reese",
        "Blake", "Hayden", "Rowan", "Emerson"
    ]

    last_names = [
        "Smith", "Brown", "Wilson", "Taylor", "Anderson", "Thomas", "Moore",
        "Martin", "Lee", "Clark", "Hall", "Young", "King", "Wright", "Scott"
    ]

    role_counts = {
        "Security Guard": 18,
        "Retail Associate": 18,
        "Warehouse Associate": 15,
        "Supervisor": 9,
    }

    role_pool = []

    for role, count in role_counts.items():
        role_pool.extend([role] * count)

    random.shuffle(role_pool)

    employees = []

    for i in range(1, NUM_EMPLOYEES + 1):
        employee_id = f"EMP_{i:03d}"
        employee_name = f"{random.choice(first_names)} {random.choice(last_names)}"

        primary_role = role_pool[i - 1]

        contract_type = choose_weighted(
            ["Full-Time", "Part-Time"],
            [0.65, 0.35]
        )

        seniority_level = choose_weighted(
            ["Junior", "Intermediate", "Senior"],
            [0.40, 0.40, 0.20]
        )

        if contract_type == "Full-Time":
            min_weekly_hours = random.choice([32, 35, 37])
            max_weekly_hours = random.choice([40, 42, 44])
            max_overtime_hours = random.choice([4, 6, 8])
        else:
            min_weekly_hours = 20
            max_weekly_hours = random.choice([24, 28, 30])
            max_overtime_hours = random.choice([0, 2, 4])

        if primary_role == "Security Guard":
            base_rate = round(random.uniform(18.5, 23.0), 2)
            skills = ["Security License"]
            if random.random() < 0.65:
                skills.append("First Aid")
        elif primary_role == "Retail Associate":
            base_rate = round(random.uniform(16.5, 21.0), 2)
            skills = ["Customer Service"]
            if random.random() < 0.70:
                skills.append("Cash Handling")
            if random.random() < 0.35:
                skills.append("Inventory")
        elif primary_role == "Warehouse Associate":
            base_rate = round(random.uniform(17.5, 24.0), 2)
            skills = ["Inventory"]
            if random.random() < 0.60:
                skills.append("Forklift")
        else:
            base_rate = round(random.uniform(23.0, 31.0), 2)
            skills = ["Supervisor", "Customer Service"]
            if random.random() < 0.50:
                skills.append("First Aid")
            if random.random() < 0.40:
                skills.append("Inventory")

        if seniority_level == "Intermediate":
            base_rate += round(random.uniform(0.75, 1.50), 2)
        elif seniority_level == "Senior":
            base_rate += round(random.uniform(1.50, 3.00), 2)

        overtime_rate = round(base_rate * 1.5, 2)

        preferred_site_id = random.choice(sites_df["site_id"].tolist())

        employees.append(
            {
                "employee_id": employee_id,
                "employee_name": employee_name,
                "contract_type": contract_type,
                "primary_role": primary_role,
                "skills": format_skills(skills),
                "base_hourly_rate": round(base_rate, 2),
                "overtime_hourly_rate": overtime_rate,
                "min_weekly_hours": min_weekly_hours,
                "max_weekly_hours": max_weekly_hours,
                "max_overtime_hours": max_overtime_hours,
                "seniority_level": seniority_level,
                "preferred_site_id": preferred_site_id,
            }
        )

    return pd.DataFrame(employees)


# -----------------------------
# Generate shifts
# -----------------------------

def get_shift_template(site_type: str, shift_type: str) -> dict:
    """Return start time, end time, role, and skill requirements for a site/shift combination."""

    templates = {
        "Morning": ("07:00", "15:00", 8),
        "Evening": ("15:00", "23:00", 8),
        "Night": ("23:00", "07:00", 8),
    }

    start_time, end_time, duration_hours = templates[shift_type]

    if site_type == "Security":
        required_role = "Security Guard"
        required_skill = "Security License"
    elif site_type == "Retail":
        required_role = "Retail Associate"
        required_skill = "Customer Service"
    elif site_type == "Warehouse":
        required_role = "Warehouse Associate"
        required_skill = "Inventory"
    else:
        required_role = "Supervisor"
        required_skill = "Supervisor"

    return {
        "start_time": start_time,
        "end_time": end_time,
        "duration_hours": duration_hours,
        "required_role": required_role,
        "required_skill": required_skill,
    }


def calculate_staff_required(
    site_type: str,
    shift_type: str,
    day_of_week: str,
) -> tuple[int, str]:
    """
    Calculate final staffing demand.

    Final demand was designed to support:
    - Full-Time minimum: 64 hours over two weeks
    - Full-Time preferred target: up to 80 hours
    - Part-Time minimum: 38 hours over two weeks

    Demand is checked by role so that hours from one role are not incorrectly
    used to cover another role's contract requirements.
    """

    is_weekend = day_of_week in ["Saturday", "Sunday"]

    if site_type == "Security":
        # 24/7 security operation.
        if shift_type == "Night":
            min_staff = 3 if is_weekend else 2
            priority = "Critical"
        else:
            min_staff = 4 if is_weekend else 3
            priority = "High"

    elif site_type == "Retail":
        # Retail has stronger customer demand on weekends.
        if shift_type == "Night":
            min_staff = 0
            priority = "Normal"
        else:
            min_staff = 6 if is_weekend else 4
            priority = "High" if is_weekend else "Normal"

    elif site_type == "Warehouse":
        # Warehouse demand is strongest on weekdays.
        if shift_type == "Night":
            min_staff = 0
            priority = "Normal"
        else:
            min_staff = 3 if is_weekend else 5
            priority = "High" if not is_weekend else "Normal"

    else:  # Facility
        # Facility supervision operates morning and evening.
        if shift_type == "Night":
            min_staff = 0
            priority = "Normal"
        else:
            min_staff = 2 if is_weekend else 3
            priority = "Normal"

    return min_staff, priority


def generate_shifts(sites_df: pd.DataFrame) -> pd.DataFrame:
    """Generate all shifts across all sites and planning days."""

    shift_types = ["Morning", "Evening", "Night"]
    shifts = []
    shift_counter = 1

    for day_offset in range(PLANNING_DAYS):
        current_date = START_DATE + timedelta(days=day_offset)
        date_string = current_date.strftime("%Y-%m-%d")
        day_of_week = current_date.strftime("%A")

        for _, site in sites_df.iterrows():
            for shift_type in shift_types:
                min_staff, demand_priority = calculate_staff_required(
                    site["site_type"],
                    shift_type,
                    day_of_week,
                )

                if min_staff == 0:
                    continue

                template = get_shift_template(site["site_type"], shift_type)

                shifts.append(
                    {
                        "shift_id": f"SHIFT_{shift_counter:04d}",
                        "site_id": site["site_id"],
                        "date": date_string,
                        "day_of_week": day_of_week,
                        "shift_type": shift_type,
                        "start_time": template["start_time"],
                        "end_time": template["end_time"],
                        "duration_hours": template["duration_hours"],
                        "required_role": template["required_role"],
                        "required_skill": template["required_skill"],
                        "min_staff_required": min_staff,
                        "demand_priority": demand_priority,
                    }
                )

                shift_counter += 1

    return pd.DataFrame(shifts)


# -----------------------------
# Generate availability
# -----------------------------

def generate_availability(employees_df: pd.DataFrame, shifts_df: pd.DataFrame) -> pd.DataFrame:
    """Generate employee availability for each employee-shift pair."""

    availability_records = []

    for _, employee in employees_df.iterrows():
        for _, shift in shifts_df.iterrows():
            is_weekend = shift["day_of_week"] in ["Saturday", "Sunday"]

            if employee["contract_type"] == "Full-Time":
                base_availability_prob = 0.82
            else:
                base_availability_prob = 0.62

            if is_weekend:
                base_availability_prob -= 0.10

            if shift["shift_type"] == "Night":
                base_availability_prob -= 0.08

            if employee["preferred_site_id"] == shift["site_id"]:
                base_availability_prob += 0.06

            base_availability_prob = min(max(base_availability_prob, 0.25), 0.95)

            is_available = int(random.random() < base_availability_prob)

            if is_available == 1:
                reason = "Available"
            else:
                reason = choose_weighted(
                    ["Requested Off", "School", "Personal", "Sick"],
                    [0.45, 0.25, 0.20, 0.10],
                )

            availability_records.append(
                {
                    "employee_id": employee["employee_id"],
                    "shift_id": shift["shift_id"],
                    "is_available": is_available,
                    "availability_reason": reason,
                }
            )

    return pd.DataFrame(availability_records)


# -----------------------------
# Generate preferences
# -----------------------------

def generate_preferences(employees_df: pd.DataFrame, shifts_df: pd.DataFrame) -> pd.DataFrame:
    """Generate employee preference scores for each employee-shift pair."""

    preference_records = []

    for _, employee in employees_df.iterrows():
        for _, shift in shifts_df.iterrows():
            score = 3  # neutral baseline

            if employee["preferred_site_id"] == shift["site_id"]:
                score += 1

            if employee["contract_type"] == "Part-Time" and shift["day_of_week"] in ["Saturday", "Sunday"]:
                score += 1

            if shift["shift_type"] == "Night":
                score -= 1

            if employee["seniority_level"] == "Senior" and shift["shift_type"] == "Night":
                score -= 1

            score = int(min(max(score, 1), 5))

            if score >= 4:
                preference_type = "Preferred"
            elif score == 3:
                preference_type = "Neutral"
            else:
                preference_type = "Avoid"

            preference_records.append(
                {
                    "employee_id": employee["employee_id"],
                    "shift_id": shift["shift_id"],
                    "preference_score": score,
                    "preference_type": preference_type,
                }
            )

    return pd.DataFrame(preference_records)


# -----------------------------
# Generate historical workload
# -----------------------------

def generate_historical_workload(employees_df: pd.DataFrame) -> pd.DataFrame:
    """Generate previous week workload data for fairness analysis."""

    workload_records = []

    for _, employee in employees_df.iterrows():
        if employee["contract_type"] == "Full-Time":
            previous_week_hours = random.randint(30, 44)
        else:
            previous_week_hours = random.randint(8, 30)

        overtime_hours = max(0, previous_week_hours - 40)

        workload_records.append(
            {
                "employee_id": employee["employee_id"],
                "previous_week_hours": previous_week_hours,
                "previous_week_night_shifts": random.randint(0, 3),
                "previous_week_weekend_shifts": random.randint(0, 2),
                "previous_week_overtime_hours": overtime_hours,
            }
        )

    return pd.DataFrame(workload_records)


# -----------------------------
# Save data
# -----------------------------

def save_dataframe(df: pd.DataFrame, filename: str) -> None:
    """Save a DataFrame to the synthetic data folder."""
    output_path = SYNTHETIC_DATA_DIR / filename
    df.to_csv(output_path, index=False)
    print(f"Saved: {output_path}")


def main() -> None:
    """Run the full synthetic data generation process."""

    ensure_directories()

    print("Generating synthetic workforce scheduling dataset...")

    sites_df = generate_sites()
    employees_df = generate_employees(sites_df)
    shifts_df = generate_shifts(sites_df)
    availability_df = generate_availability(employees_df, shifts_df)
    preferences_df = generate_preferences(employees_df, shifts_df)
    historical_workload_df = generate_historical_workload(employees_df)

    save_dataframe(sites_df, "sites.csv")
    save_dataframe(employees_df, "employees.csv")
    save_dataframe(shifts_df, "shifts.csv")
    save_dataframe(availability_df, "availability.csv")
    save_dataframe(preferences_df, "preferences.csv")
    save_dataframe(historical_workload_df, "historical_workload.csv")

    print("\nSynthetic data generation complete.")
    print("-----------------------------------")
    print(f"Employees: {len(employees_df)}")
    print(f"Sites: {len(sites_df)}")
    print(f"Shifts: {len(shifts_df)}")
    print(f"Availability records: {len(availability_df)}")
    print(f"Preference records: {len(preferences_df)}")
    print(f"Historical workload records: {len(historical_workload_df)}")


if __name__ == "__main__":
    main()