"""
Final Operational Greedy Baseline Scheduler
Project: Benchmark-Inspired Multi-Site Workforce Scheduling Optimization System

Purpose
-------
Create a credible rule-based comparison schedule without mathematical
optimization.

The baseline uses the same operational eligibility and contract policy as the
optimized model, but it makes one local decision at a time. It does not search
all possible schedules globally.

Baseline priority
-----------------
1. Process the most difficult shifts first.
2. Use only available, qualified employees.
3. Enforce one shift per day, weekly limits, and the night-to-morning rest rule.
4. Prioritize:
   a. Full-Time employees below 64 hours
   b. Part-Time employees below 40 hours
   c. Full-Time employees below 80 hours
   d. Remaining eligible employees
5. Break ties using current workload, preference, skill count, wage, and ID.

Outputs
-------
- data/output/baseline_schedule.csv
- data/output/baseline_kpis.csv
- data/output/baseline_coverage.csv
"""

from pathlib import Path
import time

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SYNTHETIC_DATA_DIR = PROJECT_ROOT / "data" / "synthetic"
OUTPUT_DIR = PROJECT_ROOT / "data" / "output"


FULL_TIME_MIN_TARGET_2W = 64
FULL_TIME_IDEAL_TARGET_2W = 80
PART_TIME_OPERATIONAL_MIN_TARGET_2W = 40


def ensure_output_directory() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def load_data() -> dict[str, pd.DataFrame]:
    return {
        "employees": pd.read_csv(SYNTHETIC_DATA_DIR / "employees.csv"),
        "shifts": pd.read_csv(SYNTHETIC_DATA_DIR / "shifts.csv"),
        "availability": pd.read_csv(SYNTHETIC_DATA_DIR / "availability.csv"),
        "preferences": pd.read_csv(SYNTHETIC_DATA_DIR / "preferences.csv"),
    }


def employee_has_required_skill(employee_skills: str, required_skill: str) -> bool:
    skills = [
        skill.strip()
        for skill in str(employee_skills).split("|")
        if skill.strip()
    ]
    return required_skill in skills


def count_employee_skills(employee_skills: str) -> int:
    return len(
        [
            skill
            for skill in str(employee_skills).split("|")
            if skill.strip()
        ]
    )


def get_week_number(
    date_value: str | pd.Timestamp,
    planning_start_date: pd.Timestamp,
) -> int:
    current_date = pd.to_datetime(date_value)
    day_difference = (current_date - planning_start_date).days
    return (day_difference // 7) + 1


def build_lookup_tables(
    availability: pd.DataFrame,
    preferences: pd.DataFrame,
) -> tuple[dict, dict]:
    availability_lookup = {
        (row.employee_id, row.shift_id): int(row.is_available)
        for row in availability.itertuples(index=False)
    }
    preference_lookup = {
        (row.employee_id, row.shift_id): int(row.preference_score)
        for row in preferences.itertuples(index=False)
    }
    return availability_lookup, preference_lookup


def is_static_eligible(
    employee: pd.Series,
    shift: pd.Series,
    availability_lookup: dict,
) -> bool:
    employee_id = employee["employee_id"]
    shift_id = shift["shift_id"]

    if availability_lookup.get((employee_id, shift_id), 0) != 1:
        return False
    if employee["primary_role"] != shift["required_role"]:
        return False

    return employee_has_required_skill(
        employee["skills"],
        shift["required_skill"],
    )


def calculate_shift_difficulty(
    shifts: pd.DataFrame,
    employees: pd.DataFrame,
    availability_lookup: dict,
) -> pd.DataFrame:
    records = []

    for _, shift in shifts.iterrows():
        eligible_count = sum(
            is_static_eligible(
                employee=employee,
                shift=shift,
                availability_lookup=availability_lookup,
            )
            for _, employee in employees.iterrows()
        )

        required_staff = int(shift["min_staff_required"])
        eligible_per_position = (
            eligible_count / required_staff
            if required_staff
            else float("inf")
        )

        records.append(
            {
                "shift_id": shift["shift_id"],
                "static_eligible_count": eligible_count,
                "eligible_per_position": eligible_per_position,
            }
        )

    return pd.DataFrame(records)


def contract_priority(contract_type: str, total_hours: float) -> int:
    if contract_type == "Full-Time" and total_hours < FULL_TIME_MIN_TARGET_2W:
        return 0
    if contract_type == "Part-Time" and total_hours < PART_TIME_OPERATIONAL_MIN_TARGET_2W:
        return 1
    if contract_type == "Full-Time" and total_hours < FULL_TIME_IDEAL_TARGET_2W:
        return 2
    return 3


def violates_rest_rule(
    employee_id: str,
    shift_date: pd.Timestamp,
    shift_type: str,
    assigned_shift_type_by_date: dict,
) -> bool:
    previous_date = (
        shift_date - pd.Timedelta(days=1)
    ).strftime("%Y-%m-%d")

    next_date = (
        shift_date + pd.Timedelta(days=1)
    ).strftime("%Y-%m-%d")

    previous_shift_type = assigned_shift_type_by_date.get(
        (employee_id, previous_date)
    )
    next_shift_type = assigned_shift_type_by_date.get(
        (employee_id, next_date)
    )

    if shift_type == "Morning" and previous_shift_type == "Night":
        return True
    if shift_type == "Night" and next_shift_type == "Morning":
        return True

    return False


def build_greedy_assignments(
    employees: pd.DataFrame,
    shifts: pd.DataFrame,
    availability: pd.DataFrame,
    preferences: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    start_time = time.time()

    employees = employees.copy()
    shifts = shifts.copy()

    shifts["date"] = pd.to_datetime(shifts["date"])
    planning_start_date = shifts["date"].min()

    shifts["date_string"] = shifts["date"].dt.strftime("%Y-%m-%d")
    shifts["week_number"] = shifts["date"].apply(
        lambda value: get_week_number(value, planning_start_date)
    )

    availability_lookup, preference_lookup = build_lookup_tables(
        availability=availability,
        preferences=preferences,
    )

    difficulty = calculate_shift_difficulty(
        shifts=shifts,
        employees=employees,
        availability_lookup=availability_lookup,
    )

    shifts = shifts.merge(
        difficulty,
        on="shift_id",
        how="left",
    )

    shifts = shifts.sort_values(
        [
            "eligible_per_position",
            "static_eligible_count",
            "date",
            "start_time",
            "site_id",
            "shift_id",
        ]
    )

    weekly_hours: dict[tuple[str, int], float] = {}
    total_hours: dict[str, float] = {
        employee_id: 0.0
        for employee_id in employees["employee_id"]
    }

    assigned_date: set[tuple[str, str]] = set()
    assigned_shift_type_by_date: dict[tuple[str, str], str] = {}

    raw_assignment_records = []
    coverage_records = []

    for _, shift in shifts.iterrows():
        shift_id = shift["shift_id"]
        shift_date = pd.to_datetime(shift["date"])
        date_string = shift["date_string"]
        week_number = int(shift["week_number"])
        shift_hours = float(shift["duration_hours"])
        required_staff = int(shift["min_staff_required"])

        candidates = []

        for _, employee in employees.iterrows():
            employee_id = employee["employee_id"]

            if not is_static_eligible(
                employee=employee,
                shift=shift,
                availability_lookup=availability_lookup,
            ):
                continue

            if (employee_id, date_string) in assigned_date:
                continue

            if violates_rest_rule(
                employee_id=employee_id,
                shift_date=shift_date,
                shift_type=shift["shift_type"],
                assigned_shift_type_by_date=assigned_shift_type_by_date,
            ):
                continue

            current_week_hours = weekly_hours.get(
                (employee_id, week_number),
                0.0,
            )

            max_total_weekly_hours = float(
                employee["max_weekly_hours"]
                + employee["max_overtime_hours"]
            )

            if current_week_hours + shift_hours > max_total_weekly_hours:
                continue

            employee_total_hours = total_hours[employee_id]

            preference_score = int(
                preference_lookup.get(
                    (employee_id, shift_id),
                    3,
                )
            )

            candidates.append(
                {
                    "employee_id": employee_id,
                    "employee_name": employee["employee_name"],
                    "contract_type": employee["contract_type"],
                    "primary_role": employee["primary_role"],
                    "skills": employee["skills"],
                    "base_hourly_rate": float(employee["base_hourly_rate"]),
                    "overtime_hourly_rate": float(employee["overtime_hourly_rate"]),
                    "max_weekly_hours": float(employee["max_weekly_hours"]),
                    "current_week_hours": current_week_hours,
                    "current_total_hours": employee_total_hours,
                    "preference_score": preference_score,
                    "skill_count": count_employee_skills(employee["skills"]),
                    "priority_stage": contract_priority(
                        employee["contract_type"],
                        employee_total_hours,
                    ),
                }
            )

        candidates.sort(
            key=lambda candidate: (
                candidate["priority_stage"],
                candidate["current_total_hours"],
                candidate["current_week_hours"],
                -candidate["preference_score"],
                -candidate["skill_count"],
                candidate["base_hourly_rate"],
                candidate["employee_id"],
            )
        )

        selected_candidates = candidates[:required_staff]

        for candidate in selected_candidates:
            employee_id = candidate["employee_id"]

            raw_assignment_records.append(
                {
                    "schedule_type": "Baseline",
                    "shift_id": shift_id,
                    "employee_id": employee_id,
                    "employee_name": candidate["employee_name"],
                    "contract_type": candidate["contract_type"],
                    "site_id": shift["site_id"],
                    "date": date_string,
                    "day_of_week": shift["day_of_week"],
                    "shift_type": shift["shift_type"],
                    "start_time": shift["start_time"],
                    "end_time": shift["end_time"],
                    "required_role": shift["required_role"],
                    "required_skill": shift["required_skill"],
                    "assigned_hours": shift_hours,
                    "preference_score": candidate["preference_score"],
                    "week_number": week_number,
                }
            )

            assigned_date.add((employee_id, date_string))
            assigned_shift_type_by_date[(employee_id, date_string)] = shift["shift_type"]

            weekly_hours[(employee_id, week_number)] = (
                candidate["current_week_hours"] + shift_hours
            )

            total_hours[employee_id] = (
                candidate["current_total_hours"] + shift_hours
            )

        assigned_staff = len(selected_candidates)

        coverage_records.append(
            {
                "shift_id": shift_id,
                "site_id": shift["site_id"],
                "date": date_string,
                "shift_type": shift["shift_type"],
                "required_staff": required_staff,
                "assigned_staff": assigned_staff,
                "understaffed_count": max(0, required_staff - assigned_staff),
                "is_fully_covered": int(assigned_staff == required_staff),
                "static_eligible_count": int(shift["static_eligible_count"]),
                "eligible_per_position": float(shift["eligible_per_position"]),
            }
        )

    schedule_df = add_cost_and_overtime(
        raw_schedule=pd.DataFrame(raw_assignment_records),
        employees=employees,
    )

    coverage_df = pd.DataFrame(coverage_records)

    runtime_seconds = round(time.time() - start_time, 4)

    kpi_df = calculate_baseline_kpis(
        schedule_df=schedule_df,
        coverage_df=coverage_df,
        employees=employees,
        runtime_seconds=runtime_seconds,
    )

    return schedule_df, coverage_df, kpi_df


def add_cost_and_overtime(
    raw_schedule: pd.DataFrame,
    employees: pd.DataFrame,
) -> pd.DataFrame:
    if raw_schedule.empty:
        return raw_schedule

    employee_lookup = employees.set_index("employee_id")

    schedule = raw_schedule.copy()
    schedule["date_sort"] = pd.to_datetime(schedule["date"])

    schedule = schedule.sort_values(
        [
            "employee_id",
            "week_number",
            "date_sort",
            "start_time",
            "shift_id",
        ]
    )

    running_week_hours: dict[tuple[str, int], float] = {}
    assignment_costs = []
    overtime_hours_list = []

    for _, assignment in schedule.iterrows():
        employee_id = assignment["employee_id"]
        week_number = int(assignment["week_number"])
        shift_hours = float(assignment["assigned_hours"])

        employee = employee_lookup.loc[employee_id]

        current_week_hours = running_week_hours.get(
            (employee_id, week_number),
            0.0,
        )

        regular_threshold = float(employee["max_weekly_hours"])

        regular_hours_available = max(
            0.0,
            regular_threshold - current_week_hours,
        )

        regular_hours = min(
            shift_hours,
            regular_hours_available,
        )

        overtime_hours = max(
            0.0,
            shift_hours - regular_hours,
        )

        assignment_cost = (
            regular_hours * float(employee["base_hourly_rate"])
            + overtime_hours * float(employee["overtime_hourly_rate"])
        )

        assignment_costs.append(round(assignment_cost, 2))
        overtime_hours_list.append(overtime_hours)

        running_week_hours[(employee_id, week_number)] = (
            current_week_hours + shift_hours
        )

    schedule["assignment_cost"] = assignment_costs
    schedule["overtime_hours"] = overtime_hours_list
    schedule = schedule.drop(columns=["date_sort"])

    return schedule.sort_values(
        [
            "date",
            "start_time",
            "site_id",
            "employee_name",
        ]
    ).reset_index(drop=True)


def calculate_contract_group_fairness_score(
    schedule_df: pd.DataFrame,
    employees: pd.DataFrame,
) -> float:
    hours = (
        schedule_df.groupby("employee_id")["assigned_hours"]
        .sum()
        .reset_index()
    )

    employee_hours = employees[
        [
            "employee_id",
            "primary_role",
            "contract_type",
        ]
    ].merge(
        hours,
        on="employee_id",
        how="left",
    )

    employee_hours["assigned_hours"] = (
        employee_hours["assigned_hours"].fillna(0)
    )

    weighted_std_sum = 0.0
    total_employee_count = 0

    for _, group in employee_hours.groupby(
        ["primary_role", "contract_type"]
    ):
        group_count = len(group)
        group_std = float(group["assigned_hours"].std(ddof=0))

        weighted_std_sum += group_std * group_count
        total_employee_count += group_count

    average_std = (
        weighted_std_sum / total_employee_count
        if total_employee_count
        else 0.0
    )

    return round(max(0.0, 100.0 - average_std), 2)


def calculate_baseline_kpis(
    schedule_df: pd.DataFrame,
    coverage_df: pd.DataFrame,
    employees: pd.DataFrame,
    runtime_seconds: float,
) -> pd.DataFrame:
    total_required_staff = int(coverage_df["required_staff"].sum())
    total_assigned_staff = int(coverage_df["assigned_staff"].sum())

    coverage_rate = (
        total_assigned_staff / total_required_staff * 100
        if total_required_staff
        else 0.0
    )

    total_labor_cost = (
        float(schedule_df["assignment_cost"].sum())
        if not schedule_df.empty
        else 0.0
    )

    total_overtime_hours = (
        float(schedule_df["overtime_hours"].sum())
        if not schedule_df.empty
        else 0.0
    )

    average_preference_score = (
        float(schedule_df["preference_score"].mean())
        if not schedule_df.empty
        else 0.0
    )

    fairness_score = (
        calculate_contract_group_fairness_score(
            schedule_df=schedule_df,
            employees=employees,
        )
        if not schedule_df.empty
        else 0.0
    )

    if schedule_df.empty:
        employee_hours = pd.DataFrame(
            columns=["employee_id", "assigned_hours"]
        )
    else:
        employee_hours = (
            schedule_df.groupby("employee_id")["assigned_hours"]
            .sum()
            .reset_index()
        )

    employee_hours = employees[
        ["employee_id", "contract_type"]
    ].merge(
        employee_hours,
        on="employee_id",
        how="left",
    )

    employee_hours["assigned_hours"] = (
        employee_hours["assigned_hours"].fillna(0)
    )

    full_time_success = int(
        (
            employee_hours.loc[
                employee_hours["contract_type"] == "Full-Time",
                "assigned_hours",
            ]
            >= FULL_TIME_MIN_TARGET_2W
        ).sum()
    )

    part_time_success = int(
        (
            employee_hours.loc[
                employee_hours["contract_type"] == "Part-Time",
                "assigned_hours",
            ]
            >= PART_TIME_OPERATIONAL_MIN_TARGET_2W
        ).sum()
    )

    row = {
        "schedule_type": "Baseline",
        "baseline_method": "Operational greedy heuristic",
        "total_labor_cost": round(total_labor_cost, 2),
        "total_overtime_hours": round(total_overtime_hours, 2),
        "coverage_rate": round(coverage_rate, 2),
        "understaffed_shifts": int(
            (coverage_df["understaffed_count"] > 0).sum()
        ),
        "unfilled_staff_positions": int(
            coverage_df["understaffed_count"].sum()
        ),
        "total_required_staff": total_required_staff,
        "total_assigned_staff": total_assigned_staff,
        "average_preference_score": round(
            average_preference_score,
            2,
        ),
        "fairness_score": fairness_score,
        "solver_runtime_seconds": runtime_seconds,
        "full_time_employees_meeting_64": full_time_success,
        "part_time_employees_meeting_40": part_time_success,
    }

    return pd.DataFrame([row])


def save_outputs(
    schedule_df: pd.DataFrame,
    coverage_df: pd.DataFrame,
    kpi_df: pd.DataFrame,
) -> None:
    schedule_path = OUTPUT_DIR / "baseline_schedule.csv"
    coverage_path = OUTPUT_DIR / "baseline_coverage.csv"
    kpi_path = OUTPUT_DIR / "baseline_kpis.csv"

    schedule_df.to_csv(schedule_path, index=False)
    coverage_df.to_csv(coverage_path, index=False)
    kpi_df.to_csv(kpi_path, index=False)

    print(f"Saved baseline schedule: {schedule_path}")
    print(f"Saved baseline coverage: {coverage_path}")
    print(f"Saved baseline KPIs: {kpi_path}")


def print_summary(
    schedule_df: pd.DataFrame,
    coverage_df: pd.DataFrame,
    kpi_df: pd.DataFrame,
) -> None:
    print("\nOperational Greedy Baseline Summary")
    print("-----------------------------------")
    print(kpi_df.to_string(index=False))

    if schedule_df.empty:
        return

    employee_hours = (
        schedule_df.groupby(
            [
                "contract_type",
                "employee_id",
                "employee_name",
            ]
        )["assigned_hours"]
        .sum()
        .reset_index()
    )

    print("\nHours by contract type:")
    print(
        employee_hours.groupby("contract_type")
        .agg(
            employee_count=("employee_id", "count"),
            average_hours=("assigned_hours", "mean"),
            median_hours=("assigned_hours", "median"),
            min_hours=("assigned_hours", "min"),
            max_hours=("assigned_hours", "max"),
        )
        .round(2)
        .to_string()
    )

    understaffed = coverage_df.loc[
        coverage_df["understaffed_count"] > 0
    ]

    if understaffed.empty:
        print("\nCoverage result: Every shift is fully covered.")
    else:
        print("\nUnderstaffed shifts:")
        print(
            understaffed[
                [
                    "shift_id",
                    "site_id",
                    "date",
                    "shift_type",
                    "required_staff",
                    "assigned_staff",
                    "understaffed_count",
                ]
            ].to_string(index=False)
        )


def main() -> None:
    ensure_output_directory()

    print("Building operational greedy baseline schedule...")

    data = load_data()

    schedule_df, coverage_df, kpi_df = build_greedy_assignments(
        employees=data["employees"],
        shifts=data["shifts"],
        availability=data["availability"],
        preferences=data["preferences"],
    )

    save_outputs(
        schedule_df=schedule_df,
        coverage_df=coverage_df,
        kpi_df=kpi_df,
    )

    print_summary(
        schedule_df=schedule_df,
        coverage_df=coverage_df,
        kpi_df=kpi_df,
    )

    print("\nOperational greedy baseline complete.")


if __name__ == "__main__":
    main()
