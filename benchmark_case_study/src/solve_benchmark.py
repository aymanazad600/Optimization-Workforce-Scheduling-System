"""
Solve the official 5_7_10_2 multi-activity shift-scheduling benchmark.

The model follows the official interval-level formulation:

* 15-minute intervals over a seven-day horizon
* shifts of 6 to 10 hours
* official permitted shift-start times
* at most one shift start per employee per calendar day
* at least 14 hours of rest between adjacent-day shifts
* employee minimum and maximum workload limits
* no more than five shift-start days in any six consecutive calendar days
* at least one continuous hour on an activity after switching to it
* interval-level minimum activity coverage
* quadratic overstaffing above preferred maximum coverage

Heavy optimization is performed locally by OR-Tools CP-SAT.
"""

from __future__ import annotations

import argparse
import csv
import os
from dataclasses import dataclass
from datetime import datetime, time, timedelta
from pathlib import Path
import sys
import time as clock

from ortools.sat.python import cp_model

from benchmark_parser import parse_benchmark, validate_parsed_data


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "data" / "output" / "benchmark_solution"


@dataclass(frozen=True)
class ShiftCandidate:
    candidate_id: int
    calendar_day: int
    start_interval: int
    end_interval: int
    duration_intervals: int
    start_datetime: datetime
    end_datetime: datetime


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Solve benchmark instance 5_7_10_2 with CP-SAT."
    )
    parser.add_argument(
        "--time-limit",
        type=float,
        default=1800.0,
        help="Maximum solver time in seconds (default: 1800).",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=max(1, (os.cpu_count() or 2) - 1),
        help="Parallel solver workers (default: CPU count minus one).",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help="Directory for solution CSV and text files.",
    )
    parser.add_argument(
        "--log-search",
        action="store_true",
        help="Print detailed CP-SAT search logs.",
    )
    return parser.parse_args()


def minutes_from_midnight(value: str) -> int:
    hour_text, minute_text = value.split(":")
    return int(hour_text) * 60 + int(minute_text)


def permitted_start_minutes(shared_contract: dict) -> list[int]:
    values: set[int] = set()

    for time_range in shared_contract["shift_start_ranges"]:
        minimum = time_range["minimum"]
        maximum = time_range["maximum"]

        if minimum is None or maximum is None:
            raise ValueError("A shift-start range is incomplete.")

        first = minutes_from_midnight(minimum)
        last = minutes_from_midnight(maximum)

        if last < first:
            raise ValueError(
                f"Shift-start range crosses midnight: {minimum}-{maximum}"
            )

        values.update(range(first, last + 1, 15))

    return sorted(values)


def build_shift_candidates(
    data: dict,
    horizon_start: datetime,
    horizon_end: datetime,
) -> tuple[list[ShiftCandidate], dict[int, list[ShiftCandidate]]]:
    shared = data["contracts"]["All"]
    interval_minutes = data["interval_length_minutes"]
    minimum_length = shared["minimum_shift_minutes"]
    maximum_length = shared["maximum_shift_minutes"]

    if minimum_length is None or maximum_length is None:
        raise ValueError("Shared shift-length limits are missing.")

    duration_values = range(
        minimum_length // interval_minutes,
        maximum_length // interval_minutes + 1,
    )
    start_minutes = permitted_start_minutes(shared)

    calendar_start = horizon_start.date()
    calendar_end = horizon_end.date()
    number_of_calendar_days = (calendar_end - calendar_start).days + 1

    candidates: list[ShiftCandidate] = []
    by_day: dict[int, list[ShiftCandidate]] = {
        day: [] for day in range(number_of_calendar_days)
    }

    next_id = 0

    for day in range(number_of_calendar_days):
        date_value = calendar_start + timedelta(days=day)

        for minute_value in start_minutes:
            start_datetime = datetime.combine(
                date_value,
                time(
                    hour=minute_value // 60,
                    minute=minute_value % 60,
                ),
            )

            if not horizon_start <= start_datetime < horizon_end:
                continue

            start_interval = int(
                (start_datetime - horizon_start).total_seconds()
                // (interval_minutes * 60)
            )

            for duration in duration_values:
                end_interval = start_interval + duration
                end_datetime = (
                    start_datetime
                    + timedelta(minutes=duration * interval_minutes)
                )

                if end_datetime > horizon_end:
                    continue

                candidate = ShiftCandidate(
                    candidate_id=next_id,
                    calendar_day=day,
                    start_interval=start_interval,
                    end_interval=end_interval,
                    duration_intervals=duration,
                    start_datetime=start_datetime,
                    end_datetime=end_datetime,
                )
                candidates.append(candidate)
                by_day[day].append(candidate)
                next_id += 1

    return candidates, by_day


def employee_workload_limits(
    data: dict,
    employee_id: str,
) -> tuple[int, int]:
    employee = data["employees"][employee_id]
    minimum_values = []
    maximum_values = []

    for contract_id in employee.contract_ids:
        contract = data["contracts"][contract_id]

        if contract["minimum_total_minutes"] is not None:
            minimum_values.append(contract["minimum_total_minutes"])

        if contract["maximum_total_minutes"] is not None:
            maximum_values.append(contract["maximum_total_minutes"])

    if not minimum_values or not maximum_values:
        raise ValueError(
            f"Workload limits are missing for employee {employee_id}."
        )

    return max(minimum_values), min(maximum_values)


class ProgressPrinter(cp_model.CpSolverSolutionCallback):
    def __init__(self) -> None:
        super().__init__()
        self.solution_count = 0
        self.started = clock.monotonic()

    def on_solution_callback(self) -> None:
        self.solution_count += 1
        elapsed = clock.monotonic() - self.started
        print(
            f"[solution {self.solution_count:>3}] "
            f"time={elapsed:>8.1f}s  "
            f"objective={self.objective_value:>12.0f}  "
            f"best_bound={self.best_objective_bound:>12.0f}",
            flush=True,
        )


def build_and_solve(
    data: dict,
    time_limit: float,
    workers: int,
    log_search: bool,
) -> tuple[
    cp_model.CpSolver,
    int,
    dict,
]:
    interval_minutes = data["interval_length_minutes"]
    horizon_start = datetime.combine(data["start_date"], time(6, 0))
    horizon_end = datetime.combine(data["end_date"], time(6, 0))
    number_of_intervals = int(
        (horizon_end - horizon_start).total_seconds()
        // (interval_minutes * 60)
    )

    employee_ids = sorted(data["employees"], key=int)
    task_ids = sorted(data["tasks"], key=int)
    shared = data["contracts"]["All"]

    candidates, candidates_by_day = build_shift_candidates(
        data,
        horizon_start,
        horizon_end,
    )
    number_of_days = len(candidates_by_day)

    coverage_lookup = {
        (
            int(
                (row.start - horizon_start).total_seconds()
                // (interval_minutes * 60)
            ),
            row.task_id,
        ): row
        for row in data["coverage"]
    }

    expected_keys = {
        (interval, task_id)
        for interval in range(number_of_intervals)
        for task_id in task_ids
    }

    if set(coverage_lookup) != expected_keys:
        missing = expected_keys - set(coverage_lookup)
        extra = set(coverage_lookup) - expected_keys
        raise ValueError(
            "Coverage rows do not match the full interval/task grid. "
            f"Missing={len(missing)}, extra={len(extra)}"
        )

    print("=" * 72)
    print("BUILDING EXACT BENCHMARK CP-SAT MODEL")
    print("=" * 72)
    print(f"Employees:                 {len(employee_ids)}")
    print(f"Activities:                {len(task_ids)}")
    print(f"15-minute intervals:       {number_of_intervals}")
    print(f"Calendar days represented: {number_of_days}")
    print(f"Shift candidates/day set:  {len(candidates)}")
    print(f"Time limit:                {time_limit:.0f} seconds")
    print(f"Parallel workers:          {workers}")

    model = cp_model.CpModel()

    shift_choice = {}
    shift_active = {}
    shift_start = {}
    shift_end = {}

    for employee_id in employee_ids:
        for day, day_candidates in candidates_by_day.items():
            choices = []

            for candidate in day_candidates:
                variable = model.new_bool_var(
                    f"shift_e{employee_id}_c{candidate.candidate_id}"
                )
                shift_choice[(employee_id, candidate.candidate_id)] = variable
                choices.append(variable)

            active = model.new_bool_var(
                f"shift_active_e{employee_id}_d{day}"
            )
            shift_active[(employee_id, day)] = active

            if choices:
                model.add(sum(choices) == active)
            else:
                model.add(active == 0)

            start_variable = model.new_int_var(
                0,
                number_of_intervals,
                f"shift_start_e{employee_id}_d{day}",
            )
            end_variable = model.new_int_var(
                0,
                number_of_intervals,
                f"shift_end_e{employee_id}_d{day}",
            )
            shift_start[(employee_id, day)] = start_variable
            shift_end[(employee_id, day)] = end_variable

            if choices:
                model.add(
                    start_variable
                    == sum(
                        candidate.start_interval
                        * shift_choice[
                            (employee_id, candidate.candidate_id)
                        ]
                        for candidate in day_candidates
                    )
                )
                model.add(
                    end_variable
                    == sum(
                        candidate.end_interval
                        * shift_choice[
                            (employee_id, candidate.candidate_id)
                        ]
                        for candidate in day_candidates
                    )
                )
            else:
                model.add(start_variable == 0)
                model.add(end_variable == 0)

    rest_intervals = shared["minimum_rest_minutes"] // interval_minutes

    for employee_id in employee_ids:
        for day in range(number_of_days - 1):
            model.add(
                shift_end[(employee_id, day)] + rest_intervals
                <= shift_start[(employee_id, day + 1)]
            ).only_enforce_if(
                [
                    shift_active[(employee_id, day)],
                    shift_active[(employee_id, day + 1)],
                ]
            )

    maximum_consecutive = shared["maximum_consecutive_shifts"]

    if maximum_consecutive is None:
        raise ValueError("Maximum consecutive-shift rule is missing.")

    window_size = maximum_consecutive + 1

    for employee_id in employee_ids:
        for first_day in range(number_of_days - window_size + 1):
            model.add(
                sum(
                    shift_active[(employee_id, day)]
                    for day in range(first_day, first_day + window_size)
                )
                <= maximum_consecutive
            )

    working = {}
    activity = {}

    covering_candidates: dict[int, list[ShiftCandidate]] = {
        interval: [] for interval in range(number_of_intervals)
    }

    for candidate in candidates:
        for interval in range(
            candidate.start_interval,
            candidate.end_interval,
        ):
            covering_candidates[interval].append(candidate)

    for employee_id in employee_ids:
        for interval in range(number_of_intervals):
            work_variable = model.new_bool_var(
                f"working_e{employee_id}_i{interval}"
            )
            working[(employee_id, interval)] = work_variable

            relevant_choices = [
                shift_choice[(employee_id, candidate.candidate_id)]
                for candidate in covering_candidates[interval]
            ]

            if relevant_choices:
                model.add(sum(relevant_choices) == work_variable)
            else:
                model.add(work_variable == 0)

            task_variables = []

            for task_id in task_ids:
                variable = model.new_bool_var(
                    f"activity_e{employee_id}_i{interval}_a{task_id}"
                )
                activity[(employee_id, interval, task_id)] = variable
                task_variables.append(variable)

            model.add(sum(task_variables) == work_variable)

    for employee_id in employee_ids:
        minimum_minutes, maximum_minutes = employee_workload_limits(
            data,
            employee_id,
        )
        total_work_intervals = sum(
            working[(employee_id, interval)]
            for interval in range(number_of_intervals)
        )
        model.add(
            total_work_intervals * interval_minutes >= minimum_minutes
        )
        model.add(
            total_work_intervals * interval_minutes <= maximum_minutes
        )

    for employee_id in employee_ids:
        for task_id in task_ids:
            task_rule = shared["task_lengths"].get(task_id)

            if task_rule is None:
                raise ValueError(
                    f"Minimum duration rule is missing for task {task_id}."
                )

            minimum_task_intervals = (
                task_rule["minimum_minutes"] // interval_minutes
            )

            for interval in range(number_of_intervals):
                current = activity[(employee_id, interval, task_id)]
                block_start = model.new_bool_var(
                    f"block_start_e{employee_id}_i{interval}_a{task_id}"
                )

                if interval == 0:
                    model.add(block_start == current)
                else:
                    previous = activity[
                        (employee_id, interval - 1, task_id)
                    ]
                    model.add(block_start <= current)
                    model.add(block_start + previous <= 1)
                    model.add(block_start >= current - previous)

                if interval + minimum_task_intervals > number_of_intervals:
                    model.add(block_start == 0)
                    continue

                for offset in range(minimum_task_intervals):
                    model.add(
                        activity[
                            (employee_id, interval + offset, task_id)
                        ]
                        == 1
                    ).only_enforce_if(block_start)

    excess = {}
    squared_excess = {}
    objective_terms = []

    for interval in range(number_of_intervals):
        for task_id in task_ids:
            requirement = coverage_lookup[(interval, task_id)]
            assigned = sum(
                activity[(employee_id, interval, task_id)]
                for employee_id in employee_ids
            )
            model.add(assigned >= requirement.minimum)

            excess_variable = model.new_int_var(
                0,
                len(employee_ids),
                f"excess_i{interval}_a{task_id}",
            )
            squared_variable = model.new_int_var(
                0,
                len(employee_ids) ** 2,
                f"squared_excess_i{interval}_a{task_id}",
            )
            excess[(interval, task_id)] = excess_variable
            squared_excess[(interval, task_id)] = squared_variable

            difference = model.new_int_var(
                -len(employee_ids),
                len(employee_ids),
                f"cover_difference_i{interval}_a{task_id}",
            )
            model.add(
                difference == assigned - requirement.preferred_maximum
            )
            model.add_max_equality(excess_variable, [difference, 0])
            model.add_multiplication_equality(
                squared_variable,
                [excess_variable, excess_variable],
            )
            objective_terms.append(
                requirement.maximum_weight * squared_variable
            )

    model.minimize(sum(objective_terms))

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit
    solver.parameters.num_search_workers = workers
    solver.parameters.log_search_progress = log_search
    solver.parameters.cp_model_presolve = True
    solver.parameters.linearization_level = 2

    callback = ProgressPrinter()

    print("\nModel built. Starting OR-Tools CP-SAT search...")
    print("Obtaining a feasible solution may take time. Let the command continue.")
    solve_started = clock.monotonic()
    status = solver.solve(model, callback)
    elapsed = clock.monotonic() - solve_started

    variables = {
        "employee_ids": employee_ids,
        "task_ids": task_ids,
        "horizon_start": horizon_start,
        "horizon_end": horizon_end,
        "number_of_intervals": number_of_intervals,
        "number_of_days": number_of_days,
        "candidates": candidates,
        "candidates_by_day": candidates_by_day,
        "shift_choice": shift_choice,
        "shift_active": shift_active,
        "working": working,
        "activity": activity,
        "coverage_lookup": coverage_lookup,
        "excess": excess,
        "squared_excess": squared_excess,
        "elapsed": elapsed,
        "solution_count": callback.solution_count,
    }
    return solver, status, variables


def write_solution_files(
    data: dict,
    solver: cp_model.CpSolver,
    status: int,
    variables: dict,
    output_dir: Path,
) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)

    status_name = solver.status_name(status)
    summary_path = output_dir / "solver_summary.txt"

    summary_lines = [
        "OFFICIAL BENCHMARK SOLVER SUMMARY",
        "=" * 40,
        f"Status: {status_name}",
        f"Runtime seconds: {variables['elapsed']:.3f}",
        f"Solutions observed: {variables['solution_count']}",
        f"Conflicts: {solver.num_conflicts}",
        f"Branches: {solver.num_branches}",
        f"Wall time seconds: {solver.wall_time:.3f}",
    ]

    if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        summary_lines.extend(
            [
                f"Objective value: {solver.objective_value:.0f}",
                f"Best objective bound: {solver.best_objective_bound:.0f}",
            ]
        )

    summary_path.write_text("\n".join(summary_lines) + "\n")

    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return

    employee_ids = variables["employee_ids"]
    task_ids = variables["task_ids"]
    horizon_start = variables["horizon_start"]
    number_of_intervals = variables["number_of_intervals"]
    candidates_by_day = variables["candidates_by_day"]
    shift_choice = variables["shift_choice"]
    activity = variables["activity"]
    coverage_lookup = variables["coverage_lookup"]
    interval_minutes = data["interval_length_minutes"]

    shifts_path = output_dir / "employee_shifts.csv"

    with shifts_path.open("w", newline="") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "employee_id",
                "shift_start",
                "shift_end",
                "duration_minutes",
                "calendar_start_day",
            ],
        )
        writer.writeheader()

        for employee_id in employee_ids:
            for day, candidates in candidates_by_day.items():
                for candidate in candidates:
                    choice = shift_choice[
                        (employee_id, candidate.candidate_id)
                    ]

                    if solver.value(choice):
                        writer.writerow(
                            {
                                "employee_id": employee_id,
                                "shift_start": (
                                    candidate.start_datetime.isoformat(
                                        sep=" "
                                    )
                                ),
                                "shift_end": (
                                    candidate.end_datetime.isoformat(
                                        sep=" "
                                    )
                                ),
                                "duration_minutes": (
                                    candidate.duration_intervals
                                    * interval_minutes
                                ),
                                "calendar_start_day": day,
                            }
                        )

    assignments_path = output_dir / "activity_assignments.csv"

    with assignments_path.open("w", newline="") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "employee_id",
                "interval_start",
                "interval_end",
                "task_id",
            ],
        )
        writer.writeheader()

        for employee_id in employee_ids:
            for interval in range(number_of_intervals):
                for task_id in task_ids:
                    variable = activity[
                        (employee_id, interval, task_id)
                    ]

                    if solver.value(variable):
                        start = horizon_start + timedelta(
                            minutes=interval * interval_minutes
                        )
                        end = start + timedelta(minutes=interval_minutes)
                        writer.writerow(
                            {
                                "employee_id": employee_id,
                                "interval_start": start.isoformat(sep=" "),
                                "interval_end": end.isoformat(sep=" "),
                                "task_id": task_id,
                            }
                        )

    workload_path = output_dir / "employee_workload.csv"

    with workload_path.open("w", newline="") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "employee_id",
                "minimum_minutes",
                "assigned_minutes",
                "maximum_minutes",
            ],
        )
        writer.writeheader()

        for employee_id in employee_ids:
            minimum_minutes, maximum_minutes = employee_workload_limits(
                data,
                employee_id,
            )
            assigned_intervals = sum(
                solver.value(
                    variables["working"][(employee_id, interval)]
                )
                for interval in range(number_of_intervals)
            )
            writer.writerow(
                {
                    "employee_id": employee_id,
                    "minimum_minutes": minimum_minutes,
                    "assigned_minutes": (
                        assigned_intervals * interval_minutes
                    ),
                    "maximum_minutes": maximum_minutes,
                }
            )

    coverage_path = output_dir / "coverage_results.csv"

    with coverage_path.open("w", newline="") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "interval_start",
                "interval_end",
                "task_id",
                "minimum_required",
                "preferred_maximum",
                "assigned",
                "excess",
                "squared_excess",
                "weighted_penalty",
            ],
        )
        writer.writeheader()

        for interval in range(number_of_intervals):
            interval_start = horizon_start + timedelta(
                minutes=interval * interval_minutes
            )
            interval_end = interval_start + timedelta(
                minutes=interval_minutes
            )

            for task_id in task_ids:
                requirement = coverage_lookup[(interval, task_id)]
                assigned = sum(
                    solver.value(
                        activity[(employee_id, interval, task_id)]
                    )
                    for employee_id in employee_ids
                )
                excess_value = solver.value(
                    variables["excess"][(interval, task_id)]
                )
                squared_value = solver.value(
                    variables["squared_excess"][(interval, task_id)]
                )
                writer.writerow(
                    {
                        "interval_start": interval_start.isoformat(
                            sep=" "
                        ),
                        "interval_end": interval_end.isoformat(sep=" "),
                        "task_id": task_id,
                        "minimum_required": requirement.minimum,
                        "preferred_maximum": (
                            requirement.preferred_maximum
                        ),
                        "assigned": assigned,
                        "excess": excess_value,
                        "squared_excess": squared_value,
                        "weighted_penalty": (
                            requirement.maximum_weight * squared_value
                        ),
                    }
                )


def print_final_result(
    solver: cp_model.CpSolver,
    status: int,
    variables: dict,
    output_dir: Path,
) -> None:
    status_name = solver.status_name(status)

    print("\n" + "=" * 72)
    print("SOLVER RESULT")
    print("=" * 72)
    print(f"Status:             {status_name}")
    print(f"Runtime:            {variables['elapsed']:.2f} seconds")
    print(f"Solutions observed: {variables['solution_count']}")
    print(f"Conflicts:          {solver.num_conflicts}")
    print(f"Branches:           {solver.num_branches}")

    if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        print(f"Objective value:    {solver.objective_value:.0f}")
        print(f"Best bound:         {solver.best_objective_bound:.0f}")
        print("\nSolution files created:")
        print(f"  {output_dir / 'solver_summary.txt'}")
        print(f"  {output_dir / 'employee_shifts.csv'}")
        print(f"  {output_dir / 'activity_assignments.csv'}")
        print(f"  {output_dir / 'employee_workload.csv'}")
        print(f"  {output_dir / 'coverage_results.csv'}")
    else:
        print(
            "\nNo feasible schedule was returned within this run. "
            "This does not always prove infeasibility."
        )
        print(f"Diagnostic summary created: {output_dir / 'solver_summary.txt'}")


def main() -> None:
    arguments = parse_arguments()
    data = parse_benchmark()
    errors = validate_parsed_data(data)

    if errors:
        print("Parser validation failed:")

        for error in errors:
            print(f"  - {error}")

        raise SystemExit(1)

    solver, status, variables = build_and_solve(
        data=data,
        time_limit=arguments.time_limit,
        workers=arguments.workers,
        log_search=arguments.log_search,
    )
    write_solution_files(
        data=data,
        solver=solver,
        status=status,
        variables=variables,
        output_dir=arguments.output_dir,
    )
    print_final_result(
        solver=solver,
        status=status,
        variables=variables,
        output_dir=arguments.output_dir,
    )

    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        raise SystemExit(2)


if __name__ == "__main__":
    main()