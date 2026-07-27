"""
Final Lexicographic Workforce Optimization Model
Project: Benchmark-Inspired Multi-Site Workforce Scheduling Optimization System

Final contract policy
---------------------
1. Cover every required staffing position.
2. Give every Full-Time employee at least 64 hours over two weeks.
3. Give every Part-Time employee at least 40 operational hours over two weeks.
   The stated business target is 38 hours, but all current shifts are 8 hours,
   so 40 is the smallest feasible workload meeting that target.
4. After all minimums are satisfied, allocate remaining work to Full-Time
   employees first, up to 80 hours over two weeks.
5. Minimize overtime.
6. Among schedules with the same higher-priority results, balance workload
   within role/contract groups and improve cost, preference, and skill use.

Outputs
-------
- data/output/optimized_schedule.csv
- data/output/optimized_kpis.csv
"""

from pathlib import Path
import time

import pandas as pd
from ortools.sat.python import cp_model


# ---------------------------------------------------------------------
# Project paths
# ---------------------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SYNTHETIC_DATA_DIR = PROJECT_ROOT / "data" / "synthetic"
OUTPUT_DIR = PROJECT_ROOT / "data" / "output"


# ---------------------------------------------------------------------
# Final contract targets
# ---------------------------------------------------------------------

FULL_TIME_MIN_TARGET_2W = 64
FULL_TIME_IDEAL_TARGET_2W = 80

PART_TIME_STATED_MIN_TARGET_2W = 38
PART_TIME_OPERATIONAL_MIN_TARGET_2W = 40


# ---------------------------------------------------------------------
# Final lower-priority objective weights
# These weights cannot override coverage, contract minimums,
# Full-Time-first allocation, or minimum overtime.
# ---------------------------------------------------------------------

WEIGHT_PREFERENCE_PENALTY = 20
WEIGHT_SKILL_GAP = 5
WEIGHT_GROUP_FAIRNESS = 1


# ---------------------------------------------------------------------
# Data loading and helpers
# ---------------------------------------------------------------------

def ensure_output_directory() -> None:
    """Create the output directory if it does not exist."""

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def load_data() -> dict[str, pd.DataFrame]:
    """Load required scheduling tables."""

    return {
        "employees": pd.read_csv(SYNTHETIC_DATA_DIR / "employees.csv"),
        "shifts": pd.read_csv(SYNTHETIC_DATA_DIR / "shifts.csv"),
        "availability": pd.read_csv(SYNTHETIC_DATA_DIR / "availability.csv"),
        "preferences": pd.read_csv(SYNTHETIC_DATA_DIR / "preferences.csv"),
    }


def employee_has_required_skill(
    employee_skills: str,
    required_skill: str,
) -> bool:
    """Return True when the employee has the shift's required skill."""

    skills = [
        skill.strip()
        for skill in str(employee_skills).split("|")
        if skill.strip()
    ]

    return required_skill in skills


def count_employee_skills(employee_skills: str) -> int:
    """Count an employee's listed skills."""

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
    """Map a date to week 1 or week 2 of the planning horizon."""

    current_date = pd.to_datetime(date_value)
    day_difference = (current_date - planning_start_date).days

    return (day_difference // 7) + 1


def calculate_assignment_cost(
    employee: pd.Series,
    shift_hours: float,
    current_week_hours: float,
) -> tuple[float, float]:
    """Calculate actual assignment cost and overtime hours."""

    regular_threshold = float(employee["max_weekly_hours"])

    regular_hours_available = max(
        0.0,
        regular_threshold - current_week_hours,
    )

    regular_hours = min(
        float(shift_hours),
        regular_hours_available,
    )

    overtime_hours = max(
        0.0,
        float(shift_hours) - regular_hours,
    )

    regular_cost = (
        regular_hours
        * float(employee["base_hourly_rate"])
    )

    overtime_cost = (
        overtime_hours
        * float(employee["overtime_hourly_rate"])
    )

    return round(regular_cost + overtime_cost, 2), overtime_hours


def build_lookup_tables(
    availability: pd.DataFrame,
    preferences: pd.DataFrame,
) -> tuple[dict, dict]:
    """Build fast employee-shift lookup dictionaries."""

    availability_lookup = {
        (row.employee_id, row.shift_id): int(row.is_available)
        for row in availability.itertuples(index=False)
    }

    preference_lookup = {
        (row.employee_id, row.shift_id): int(row.preference_score)
        for row in preferences.itertuples(index=False)
    }

    return availability_lookup, preference_lookup


def is_employee_eligible_for_shift(
    employee: pd.Series,
    shift: pd.Series,
    availability_lookup: dict,
) -> bool:
    """Check availability, role, and skill eligibility."""

    key = (
        employee["employee_id"],
        shift["shift_id"],
    )

    if availability_lookup.get(key, 0) != 1:
        return False

    if employee["primary_role"] != shift["required_role"]:
        return False

    return employee_has_required_skill(
        employee["skills"],
        shift["required_skill"],
    )


def configure_solver(max_seconds: int = 60) -> cp_model.CpSolver:
    """Create a reproducible CP-SAT solver."""

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = max_seconds
    solver.parameters.num_search_workers = 8
    solver.parameters.random_seed = 42

    return solver


def require_solution(
    status: int,
    solver: cp_model.CpSolver,
    stage_name: str,
) -> None:
    """Raise a clear error when a stage has no feasible solution."""

    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        raise RuntimeError(
            f"{stage_name} failed. Solver status: "
            f"{solver.StatusName(status)}"
        )


# ---------------------------------------------------------------------
# Main optimization
# ---------------------------------------------------------------------

def solve_optimized_schedule(
    employees: pd.DataFrame,
    shifts: pd.DataFrame,
    availability: pd.DataFrame,
    preferences: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Build and solve the final lexicographic scheduling model."""

    total_start_time = time.time()

    employees = employees.copy()
    shifts = shifts.copy()

    shifts["date"] = pd.to_datetime(shifts["date"])
    planning_start_date = shifts["date"].min()

    shifts["date_string"] = shifts["date"].dt.strftime("%Y-%m-%d")
    shifts["week_number"] = shifts["date"].apply(
        lambda value: get_week_number(
            value,
            planning_start_date,
        )
    )

    availability_lookup, preference_lookup = build_lookup_tables(
        availability=availability,
        preferences=preferences,
    )

    employee_lookup = employees.set_index("employee_id")
    shift_lookup = shifts.set_index("shift_id")

    employee_ids = employees["employee_id"].tolist()
    shift_ids = shifts["shift_id"].tolist()
    week_numbers = sorted(shifts["week_number"].unique())

    total_required_hours = int(
        (
            shifts["duration_hours"]
            * shifts["min_staff_required"]
        ).sum()
    )

    model = cp_model.CpModel()

    x: dict[tuple[str, str], cp_model.IntVar] = {}

    for _, employee in employees.iterrows():
        for _, shift in shifts.iterrows():
            if is_employee_eligible_for_shift(
                employee=employee,
                shift=shift,
                availability_lookup=availability_lookup,
            ):
                employee_id = employee["employee_id"]
                shift_id = shift["shift_id"]

                x[(employee_id, shift_id)] = model.NewBoolVar(
                    f"x_{employee_id}_{shift_id}"
                )

    print(f"Created {len(x)} eligible assignment variables.")

    # Hard constraint 1: exact shift coverage
    for _, shift in shifts.iterrows():
        shift_id = shift["shift_id"]
        required_staff = int(shift["min_staff_required"])

        eligible_variables = [
            x[(employee_id, shift_id)]
            for employee_id in employee_ids
            if (employee_id, shift_id) in x
        ]

        if len(eligible_variables) < required_staff:
            raise ValueError(
                f"Shift {shift_id} requires {required_staff} employees "
                f"but only {len(eligible_variables)} eligible variables exist."
            )

        model.Add(sum(eligible_variables) == required_staff)

    # Hard constraint 2: one shift per employee per day
    for employee_id in employee_ids:
        for date_string in shifts["date_string"].unique():
            date_shift_ids = shifts.loc[
                shifts["date_string"] == date_string,
                "shift_id",
            ].tolist()

            employee_day_variables = [
                x[(employee_id, shift_id)]
                for shift_id in date_shift_ids
                if (employee_id, shift_id) in x
            ]

            if employee_day_variables:
                model.Add(sum(employee_day_variables) <= 1)

    # Hard constraint 3: weekly limits and overtime variables
    overtime_variables: dict[tuple[str, int], cp_model.IntVar] = {}

    for _, employee in employees.iterrows():
        employee_id = employee["employee_id"]

        max_regular_hours = int(employee["max_weekly_hours"])
        max_overtime_hours = int(employee["max_overtime_hours"])
        max_total_weekly_hours = max_regular_hours + max_overtime_hours

        for week_number in week_numbers:
            week_shift_ids = shifts.loc[
                shifts["week_number"] == week_number,
                "shift_id",
            ].tolist()

            weekly_terms = [
                int(shift_lookup.loc[shift_id, "duration_hours"])
                * x[(employee_id, shift_id)]
                for shift_id in week_shift_ids
                if (employee_id, shift_id) in x
            ]

            weekly_hours_expression = sum(weekly_terms) if weekly_terms else 0

            model.Add(weekly_hours_expression <= max_total_weekly_hours)

            overtime_variable = model.NewIntVar(
                0,
                max_overtime_hours,
                f"overtime_{employee_id}_week_{week_number}",
            )

            model.Add(
                overtime_variable
                >= weekly_hours_expression - max_regular_hours
            )

            overtime_variables[(employee_id, week_number)] = overtime_variable

    # Hard constraint 4: night-to-morning rest rule
    night_shifts = shifts.loc[shifts["shift_type"] == "Night"]
    morning_shifts = shifts.loc[shifts["shift_type"] == "Morning"]

    for employee_id in employee_ids:
        for _, night_shift in night_shifts.iterrows():
            next_date = night_shift["date"] + pd.Timedelta(days=1)

            next_morning_ids = morning_shifts.loc[
                morning_shifts["date"] == next_date,
                "shift_id",
            ].tolist()

            night_shift_id = night_shift["shift_id"]

            for morning_shift_id in next_morning_ids:
                night_key = (employee_id, night_shift_id)
                morning_key = (employee_id, morning_shift_id)

                if night_key in x and morning_key in x:
                    model.Add(x[night_key] + x[morning_key] <= 1)

    # Employee total-hour variables and hard contract rules
    employee_total_hour_variables: dict[str, cp_model.IntVar] = {}

    max_employee_horizon_hours = max(
        FULL_TIME_IDEAL_TARGET_2W,
        int(
            (
                employees["max_weekly_hours"]
                + employees["max_overtime_hours"]
            ).max()
            * len(week_numbers)
        ),
    )

    for _, employee in employees.iterrows():
        employee_id = employee["employee_id"]

        employee_terms = [
            int(shift_lookup.loc[shift_id, "duration_hours"])
            * x[(employee_id, shift_id)]
            for shift_id in shift_ids
            if (employee_id, shift_id) in x
        ]

        total_hours_variable = model.NewIntVar(
            0,
            max_employee_horizon_hours,
            f"total_hours_{employee_id}",
        )

        model.Add(
            total_hours_variable
            == (sum(employee_terms) if employee_terms else 0)
        )

        employee_total_hour_variables[employee_id] = total_hours_variable

        if employee["contract_type"] == "Full-Time":
            model.Add(total_hours_variable >= FULL_TIME_MIN_TARGET_2W)
            model.Add(total_hours_variable <= FULL_TIME_IDEAL_TARGET_2W)
        else:
            model.Add(
                total_hours_variable
                >= PART_TIME_OPERATIONAL_MIN_TARGET_2W
            )

    # Group total variables
    group_total_variables: dict[tuple[str, str], cp_model.IntVar] = {}

    for (role, contract_type), group in employees.groupby(
        ["primary_role", "contract_type"]
    ):
        group_employee_ids = group["employee_id"].tolist()

        group_total_variable = model.NewIntVar(
            0,
            total_required_hours,
            f"group_total_{role}_{contract_type}".replace(" ", "_"),
        )

        model.Add(
            group_total_variable
            == sum(
                employee_total_hour_variables[employee_id]
                for employee_id in group_employee_ids
            )
        )

        group_total_variables[(role, contract_type)] = group_total_variable

    full_time_employee_ids = employees.loc[
        employees["contract_type"] == "Full-Time",
        "employee_id",
    ].tolist()

    total_full_time_hours_variable = model.NewIntVar(
        0,
        total_required_hours,
        "total_full_time_hours",
    )

    model.Add(
        total_full_time_hours_variable
        == sum(
            employee_total_hour_variables[employee_id]
            for employee_id in full_time_employee_ids
        )
    )

    total_overtime_variable = model.NewIntVar(
        0,
        int(
            employees["max_overtime_hours"].sum()
            * len(week_numbers)
        ),
        "total_overtime_hours",
    )

    model.Add(total_overtime_variable == sum(overtime_variables.values()))

    # Stage 1: prove final contract feasibility
    print("\nStage 1/4: Checking final contract feasibility...")
    feasibility_solver = configure_solver(max_seconds=60)
    feasibility_status = feasibility_solver.Solve(model)
    require_solution(
        feasibility_status,
        feasibility_solver,
        "Final contract feasibility stage",
    )
    print(
        "Stage 1 result: "
        f"{feasibility_solver.StatusName(feasibility_status)}"
    )

    # Stage 2: maximize Full-Time utilization after all minimums
    print(
        "Stage 2/4: Maximizing Full-Time hours "
        "after all contract minimums..."
    )

    model.Maximize(total_full_time_hours_variable)
    full_time_solver = configure_solver(max_seconds=60)
    full_time_status = full_time_solver.Solve(model)
    require_solution(
        full_time_status,
        full_time_solver,
        "Full-Time-first allocation stage",
    )

    if full_time_status != cp_model.OPTIMAL:
        raise RuntimeError(
            "Full-Time-first allocation was feasible but not proven optimal. "
            "Increase the Stage 2 time limit before accepting the final model."
        )

    best_full_time_hours = full_time_solver.Value(
        total_full_time_hours_variable
    )

    best_group_totals = {
        group_key: full_time_solver.Value(group_variable)
        for group_key, group_variable in group_total_variables.items()
    }

    model.Add(total_full_time_hours_variable == best_full_time_hours)

    for group_key, group_variable in group_total_variables.items():
        model.Add(group_variable == best_group_totals[group_key])

    print(
        "Stage 2 result: "
        f"{full_time_solver.StatusName(full_time_status)}"
    )
    print(f"Best total Full-Time hours: {best_full_time_hours}")

    # Stage 3: minimize overtime
    print("Stage 3/4: Minimizing overtime...")
    model.Minimize(total_overtime_variable)
    overtime_solver = configure_solver(max_seconds=60)
    overtime_status = overtime_solver.Solve(model)
    require_solution(
        overtime_status,
        overtime_solver,
        "Overtime minimization stage",
    )

    if overtime_status != cp_model.OPTIMAL:
        raise RuntimeError(
            "Overtime minimization was feasible but not proven optimal. "
            "Increase the Stage 3 time limit before accepting the final model."
        )

    best_overtime_hours = overtime_solver.Value(total_overtime_variable)
    model.Add(total_overtime_variable == best_overtime_hours)

    print(
        "Stage 3 result: "
        f"{overtime_solver.StatusName(overtime_status)}"
    )
    print(f"Minimum overtime hours: {best_overtime_hours}")

    # Stage 4: cost, preference, skills, and within-group fairness
    print(
        "Stage 4/4: Optimizing cost, preference, "
        "skills, and within-group fairness..."
    )

    final_objective_terms = []

    max_skill_count = int(
        employees["skills"].apply(count_employee_skills).max()
    )

    for (employee_id, shift_id), decision_variable in x.items():
        employee = employee_lookup.loc[employee_id]
        shift = shift_lookup.loc[shift_id]
        shift_hours = int(shift["duration_hours"])

        base_cost_cents = int(
            round(
                float(employee["base_hourly_rate"])
                * shift_hours
                * 100
            )
        )

        preference_score = int(
            preference_lookup.get((employee_id, shift_id), 3)
        )
        preference_penalty = 5 - preference_score

        employee_skill_count = count_employee_skills(employee["skills"])
        skill_gap = max(0, max_skill_count - employee_skill_count)

        final_objective_terms.append(
            base_cost_cents * decision_variable
        )
        final_objective_terms.append(
            WEIGHT_PREFERENCE_PENALTY
            * 100
            * preference_penalty
            * decision_variable
        )
        final_objective_terms.append(
            WEIGHT_SKILL_GAP
            * 100
            * skill_gap
            * decision_variable
        )

    for (employee_id, _week_number), overtime_variable in overtime_variables.items():
        employee = employee_lookup.loc[employee_id]
        overtime_premium_cents = int(
            round(
                (
                    float(employee["overtime_hourly_rate"])
                    - float(employee["base_hourly_rate"])
                )
                * 100
            )
        )
        final_objective_terms.append(
            overtime_premium_cents * overtime_variable
        )

    for group_key, group_total_hours in best_group_totals.items():
        role, contract_type = group_key

        group_employee_ids = employees.loc[
            (employees["primary_role"] == role)
            & (employees["contract_type"] == contract_type),
            "employee_id",
        ].tolist()

        employee_count = len(group_employee_ids)

        for employee_id in group_employee_ids:
            scaled_difference = model.NewIntVar(
                -employee_count * max_employee_horizon_hours,
                employee_count * max_employee_horizon_hours,
                (
                    f"group_difference_{role}_{contract_type}_"
                    f"{employee_id}"
                ).replace(" ", "_"),
            )

            fairness_deviation = model.NewIntVar(
                0,
                employee_count * max_employee_horizon_hours,
                (
                    f"group_deviation_{role}_{contract_type}_"
                    f"{employee_id}"
                ).replace(" ", "_"),
            )

            model.Add(
                scaled_difference
                == (
                    employee_count
                    * employee_total_hour_variables[employee_id]
                    - group_total_hours
                )
            )
            model.AddAbsEquality(fairness_deviation, scaled_difference)

            final_objective_terms.append(
                WEIGHT_GROUP_FAIRNESS
                * 100
                * fairness_deviation
            )

    model.Minimize(sum(final_objective_terms))

    final_solver = configure_solver(max_seconds=90)
    final_status = final_solver.Solve(model)
    require_solution(
        final_status,
        final_solver,
        "Final business optimization stage",
    )

    runtime_seconds = round(time.time() - total_start_time, 4)
    print(
        "Stage 4 result: "
        f"{final_solver.StatusName(final_status)}"
    )

    schedule_df = extract_solution(
        solver=final_solver,
        x=x,
        employees=employees,
        shifts=shifts,
        preference_lookup=preference_lookup,
    )

    validation_summary = validate_final_solution(
        schedule_df=schedule_df,
        employees=employees,
        shifts=shifts,
    )

    kpi_df = calculate_optimized_kpis(
        schedule_df=schedule_df,
        employees=employees,
        shifts=shifts,
        runtime_seconds=runtime_seconds,
        solver_status=final_solver.StatusName(final_status),
        final_objective_value=final_solver.ObjectiveValue(),
        best_full_time_hours=best_full_time_hours,
        best_overtime_hours=best_overtime_hours,
        validation_summary=validation_summary,
    )

    return schedule_df, kpi_df


# ---------------------------------------------------------------------
# Solution extraction and validation
# ---------------------------------------------------------------------

def extract_solution(
    solver: cp_model.CpSolver,
    x: dict,
    employees: pd.DataFrame,
    shifts: pd.DataFrame,
    preference_lookup: dict,
) -> pd.DataFrame:
    """Convert selected solver variables into schedule rows."""

    employee_lookup = employees.set_index("employee_id")
    shift_lookup = shifts.set_index("shift_id")

    selected_assignments = [
        (employee_id, shift_id)
        for (employee_id, shift_id), variable in x.items()
        if solver.Value(variable) == 1
    ]

    selected_assignments.sort(
        key=lambda pair: (
            pair[0],
            pd.to_datetime(shift_lookup.loc[pair[1], "date"]),
            str(shift_lookup.loc[pair[1], "start_time"]),
        )
    )

    planning_start_date = shifts["date"].min()
    running_weekly_hours: dict[tuple[str, int], float] = {}
    records = []

    for employee_id, shift_id in selected_assignments:
        employee = employee_lookup.loc[employee_id]
        shift = shift_lookup.loc[shift_id]

        shift_date = pd.to_datetime(shift["date"])
        date_string = shift_date.strftime("%Y-%m-%d")
        week_number = get_week_number(shift_date, planning_start_date)

        current_week_hours = running_weekly_hours.get(
            (employee_id, week_number),
            0.0,
        )

        assignment_cost, overtime_hours = calculate_assignment_cost(
            employee=employee,
            shift_hours=float(shift["duration_hours"]),
            current_week_hours=current_week_hours,
        )

        running_weekly_hours[(employee_id, week_number)] = (
            current_week_hours + float(shift["duration_hours"])
        )

        records.append(
            {
                "schedule_type": "Optimized",
                "shift_id": shift_id,
                "employee_id": employee_id,
                "employee_name": employee["employee_name"],
                "contract_type": employee["contract_type"],
                "site_id": shift["site_id"],
                "date": date_string,
                "day_of_week": shift["day_of_week"],
                "shift_type": shift["shift_type"],
                "start_time": shift["start_time"],
                "end_time": shift["end_time"],
                "required_role": shift["required_role"],
                "required_skill": shift["required_skill"],
                "assigned_hours": float(shift["duration_hours"]),
                "assignment_cost": assignment_cost,
                "overtime_hours": overtime_hours,
                "preference_score": int(
                    preference_lookup.get((employee_id, shift_id), 3)
                ),
                "week_number": week_number,
            }
        )

    return pd.DataFrame(records)


def calculate_contract_group_fairness_score(
    schedule_df: pd.DataFrame,
    employees: pd.DataFrame,
) -> float:
    """
    Calculate fairness within role/contract groups.

    Score = 100 minus the employee-weighted average of within-group
    workload standard deviations. Higher is better.
    """

    hours = (
        schedule_df.groupby("employee_id")["assigned_hours"]
        .sum()
        .reset_index()
    )

    employee_hours = employees[
        ["employee_id", "primary_role", "contract_type"]
    ].merge(hours, on="employee_id", how="left")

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

    average_within_group_std = (
        weighted_std_sum / total_employee_count
        if total_employee_count
        else 0.0
    )

    return round(max(0.0, 100.0 - average_within_group_std), 2)


def validate_final_solution(
    schedule_df: pd.DataFrame,
    employees: pd.DataFrame,
    shifts: pd.DataFrame,
) -> dict:
    """Run final business assertions before saving output."""

    required_by_shift = shifts.set_index("shift_id")[
        "min_staff_required"
    ].astype(int)

    assigned_by_shift = (
        schedule_df.groupby("shift_id")
        .size()
        .reindex(required_by_shift.index, fill_value=0)
    )

    coverage_pass = bool(
        (assigned_by_shift == required_by_shift).all()
    )

    duplicate_day_count = int(
        schedule_df.duplicated(
            subset=["employee_id", "date"],
            keep=False,
        ).sum()
    )

    hours = (
        schedule_df.groupby("employee_id")["assigned_hours"]
        .sum()
        .reset_index()
    )

    employee_hours = employees[
        ["employee_id", "contract_type"]
    ].merge(hours, on="employee_id", how="left")

    employee_hours["assigned_hours"] = (
        employee_hours["assigned_hours"].fillna(0)
    )

    full_time_hours = employee_hours.loc[
        employee_hours["contract_type"] == "Full-Time",
        "assigned_hours",
    ]

    part_time_hours = employee_hours.loc[
        employee_hours["contract_type"] == "Part-Time",
        "assigned_hours",
    ]

    full_time_min_pass = bool(
        (full_time_hours >= FULL_TIME_MIN_TARGET_2W).all()
    )
    full_time_max_pass = bool(
        (full_time_hours <= FULL_TIME_IDEAL_TARGET_2W).all()
    )
    part_time_min_pass = bool(
        (
            part_time_hours
            >= PART_TIME_OPERATIONAL_MIN_TARGET_2W
        ).all()
    )

    validation_summary = {
        "coverage_pass": coverage_pass,
        "duplicate_employee_day_count": duplicate_day_count,
        "full_time_min_pass": full_time_min_pass,
        "full_time_max_pass": full_time_max_pass,
        "part_time_min_pass": part_time_min_pass,
        "full_time_min_hours": float(full_time_hours.min()),
        "full_time_max_hours": float(full_time_hours.max()),
        "part_time_min_hours": float(part_time_hours.min()),
        "part_time_max_hours": float(part_time_hours.max()),
    }

    failed_checks = [
        name
        for name, passed in {
            "coverage": coverage_pass,
            "one shift per employee per day": duplicate_day_count == 0,
            "Full-Time minimum": full_time_min_pass,
            "Full-Time maximum": full_time_max_pass,
            "Part-Time operational minimum": part_time_min_pass,
        }.items()
        if not passed
    ]

    if failed_checks:
        raise RuntimeError(
            "Final solution validation failed: "
            + ", ".join(failed_checks)
        )

    print("\nFINAL SOLUTION VALIDATION")
    print("-------------------------")
    print("PASS: Every shift has exact required coverage")
    print("PASS: No employee works more than one shift per day")
    print(
        "PASS: Every Full-Time employee has "
        f"{FULL_TIME_MIN_TARGET_2W}–"
        f"{FULL_TIME_IDEAL_TARGET_2W} hours"
    )
    print(
        "PASS: Every Part-Time employee has at least "
        f"{PART_TIME_OPERATIONAL_MIN_TARGET_2W} hours"
    )
    print(
        "Observed Full-Time range: "
        f"{full_time_hours.min():.0f}–"
        f"{full_time_hours.max():.0f} hours"
    )
    print(
        "Observed Part-Time range: "
        f"{part_time_hours.min():.0f}–"
        f"{part_time_hours.max():.0f} hours"
    )

    return validation_summary


# ---------------------------------------------------------------------
# KPI output
# ---------------------------------------------------------------------

def calculate_optimized_kpis(
    schedule_df: pd.DataFrame,
    employees: pd.DataFrame,
    shifts: pd.DataFrame,
    runtime_seconds: float,
    solver_status: str,
    final_objective_value: float,
    best_full_time_hours: int,
    best_overtime_hours: int,
    validation_summary: dict,
) -> pd.DataFrame:
    """Calculate final optimized KPIs."""

    total_required_staff = int(shifts["min_staff_required"].sum())
    total_assigned_staff = int(len(schedule_df))

    coverage_rate = (
        total_assigned_staff / total_required_staff * 100
        if total_required_staff
        else 0.0
    )

    total_labor_cost = float(schedule_df["assignment_cost"].sum())
    total_overtime_hours = float(schedule_df["overtime_hours"].sum())
    average_preference_score = float(
        schedule_df["preference_score"].mean()
    )

    fairness_score = calculate_contract_group_fairness_score(
        schedule_df=schedule_df,
        employees=employees,
    )

    row = {
        "schedule_type": "Optimized",
        "optimization_method": "Lexicographic CP-SAT",
        "total_labor_cost": round(total_labor_cost, 2),
        "total_overtime_hours": round(total_overtime_hours, 2),
        "coverage_rate": round(coverage_rate, 2),
        "understaffed_shifts": 0,
        "total_required_staff": total_required_staff,
        "total_assigned_staff": total_assigned_staff,
        "average_preference_score": round(
            average_preference_score,
            2,
        ),
        "fairness_score": fairness_score,
        "solver_runtime_seconds": runtime_seconds,
        "solver_status": solver_status,
        "objective_value": round(final_objective_value, 2),
        "best_full_time_hours": best_full_time_hours,
        "minimum_overtime_hours": best_overtime_hours,
        "full_time_min_target": FULL_TIME_MIN_TARGET_2W,
        "full_time_ideal_target": FULL_TIME_IDEAL_TARGET_2W,
        "part_time_stated_min_target": PART_TIME_STATED_MIN_TARGET_2W,
        "part_time_operational_min_target": (
            PART_TIME_OPERATIONAL_MIN_TARGET_2W
        ),
        "lambda_preference": WEIGHT_PREFERENCE_PENALTY,
        "lambda_skill_gap": WEIGHT_SKILL_GAP,
        "lambda_group_fairness": WEIGHT_GROUP_FAIRNESS,
        **validation_summary,
    }

    return pd.DataFrame([row])


# ---------------------------------------------------------------------
# Save and display
# ---------------------------------------------------------------------

def save_outputs(
    schedule_df: pd.DataFrame,
    kpi_df: pd.DataFrame,
) -> None:
    """Save final optimized outputs."""

    schedule_path = OUTPUT_DIR / "optimized_schedule.csv"
    kpi_path = OUTPUT_DIR / "optimized_kpis.csv"

    schedule_df.to_csv(schedule_path, index=False)
    kpi_df.to_csv(kpi_path, index=False)

    print(f"Saved optimized schedule: {schedule_path}")
    print(f"Saved optimized KPIs: {kpi_path}")


def print_summary(
    schedule_df: pd.DataFrame,
    kpi_df: pd.DataFrame,
) -> None:
    """Print final schedule summary."""

    print("\nFinal Optimized Schedule Summary")
    print("--------------------------------")
    print(f"Total assignments created: {len(schedule_df)}")

    print("\nOptimized KPIs:")
    print(kpi_df.to_string(index=False))

    contract_summary = (
        schedule_df.groupby(
            ["contract_type", "employee_id", "employee_name"]
        )["assigned_hours"]
        .sum()
        .reset_index()
    )

    print("\nHours by contract type:")
    print(
        contract_summary.groupby("contract_type")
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

    print("\nTop employees by assigned hours:")
    print(
        contract_summary.sort_values(
            ["assigned_hours", "employee_id"],
            ascending=[False, True],
        )
        .head(15)
        .to_string(index=False)
    )


def main() -> None:
    """Run the final optimizer."""

    ensure_output_directory()

    print("Building final lexicographic workforce schedule...")

    data = load_data()

    schedule_df, kpi_df = solve_optimized_schedule(
        employees=data["employees"],
        shifts=data["shifts"],
        availability=data["availability"],
        preferences=data["preferences"],
    )

    save_outputs(schedule_df=schedule_df, kpi_df=kpi_df)
    print_summary(schedule_df=schedule_df, kpi_df=kpi_df)

    print("\nFinal optimization complete.")


if __name__ == "__main__":
    main()