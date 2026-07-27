"""
Independently verify a CSV solution for benchmark instance 5_7_10_2.

This script does not trust the solver model or its exported summary. It reads
the original benchmark XML through benchmark_parser.py, reconstructs the
schedule from employee_shifts.csv and activity_assignments.csv, checks every
constraint, and recalculates the official quadratic overstaffing objective.
"""

from __future__ import annotations

import argparse
import csv
from collections import defaultdict
from datetime import datetime, time, timedelta
from pathlib import Path
import re
import sys

from benchmark_parser import parse_benchmark, validate_parsed_data


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOLUTION_DIR = (
    PROJECT_ROOT / "data" / "output" / "benchmark_solution"
)
DEFAULT_REPORT = DEFAULT_SOLUTION_DIR / "verification_report.txt"


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Independently verify benchmark solution CSV files."
    )
    parser.add_argument(
        "--solution-dir",
        type=Path,
        default=DEFAULT_SOLUTION_DIR,
        help="Directory containing the five solver output files.",
    )
    parser.add_argument(
        "--report",
        type=Path,
        default=DEFAULT_REPORT,
        help="Path for the detailed verification report.",
    )
    return parser.parse_args()


def read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        raise FileNotFoundError(f"Required file not found: {path}")

    with path.open(newline="", encoding="utf-8-sig") as stream:
        return list(csv.DictReader(stream))


def parse_datetime(value: str, field: str) -> datetime:
    try:
        return datetime.fromisoformat(value)
    except ValueError as error:
        raise ValueError(f"Invalid {field} datetime: {value!r}") from error


def workload_limits(data: dict, employee_id: str) -> tuple[int, int]:
    employee = data["employees"][employee_id]
    minimums: list[int] = []
    maximums: list[int] = []

    for contract_id in employee.contract_ids:
        contract = data["contracts"][contract_id]
        if contract["minimum_total_minutes"] is not None:
            minimums.append(contract["minimum_total_minutes"])
        if contract["maximum_total_minutes"] is not None:
            maximums.append(contract["maximum_total_minutes"])

    if not minimums or not maximums:
        raise ValueError(
            f"Missing workload limits for employee {employee_id}."
        )

    return max(minimums), min(maximums)


def minutes_from_midnight(value: str) -> int:
    hour, minute = value.split(":")
    return int(hour) * 60 + int(minute)


def permitted_start_minutes(shared_contract: dict) -> set[int]:
    permitted: set[int] = set()

    for start_range in shared_contract["shift_start_ranges"]:
        first = minutes_from_midnight(start_range["minimum"])
        last = minutes_from_midnight(start_range["maximum"])
        permitted.update(range(first, last + 1, 15))

    return permitted


def parse_claimed_objective(summary_path: Path) -> int | None:
    if not summary_path.exists():
        return None

    text = summary_path.read_text(encoding="utf-8")
    match = re.search(r"^Objective value:\s*([0-9]+)", text, re.MULTILINE)
    return int(match.group(1)) if match else None


def add_error(errors: list[str], message: str, limit: int = 250) -> None:
    if len(errors) < limit:
        errors.append(message)


def verify(
    data: dict,
    solution_dir: Path,
) -> tuple[list[str], list[str], dict[str, int | float | str]]:
    errors: list[str] = []
    notes: list[str] = []
    shared = data["contracts"]["All"]
    interval_minutes = data["interval_length_minutes"]
    interval_delta = timedelta(minutes=interval_minutes)
    horizon_start = datetime.combine(data["start_date"], time(6, 0))
    horizon_end = datetime.combine(data["end_date"], time(6, 0))
    employee_ids = set(data["employees"])
    task_ids = set(data["tasks"])
    permitted_minutes = permitted_start_minutes(shared)

    shift_rows = read_csv(solution_dir / "employee_shifts.csv")
    assignment_rows = read_csv(
        solution_dir / "activity_assignments.csv"
    )
    workload_rows = read_csv(solution_dir / "employee_workload.csv")
    coverage_rows = read_csv(solution_dir / "coverage_results.csv")

    shifts_by_employee: dict[
        str, list[tuple[datetime, datetime, int]]
    ] = defaultdict(list)
    shift_keys: set[tuple[str, datetime]] = set()

    minimum_shift = shared["minimum_shift_minutes"]
    maximum_shift = shared["maximum_shift_minutes"]

    for row_number, row in enumerate(shift_rows, start=2):
        employee_id = row["employee_id"]
        start = parse_datetime(row["shift_start"], "shift_start")
        end = parse_datetime(row["shift_end"], "shift_end")

        try:
            exported_duration = int(row["duration_minutes"])
            exported_day = int(row["calendar_start_day"])
        except ValueError:
            add_error(errors, f"Shift row {row_number}: invalid integer.")
            continue

        if employee_id not in employee_ids:
            add_error(
                errors,
                f"Shift row {row_number}: unknown employee {employee_id}.",
            )

        if not horizon_start <= start < horizon_end or end > horizon_end:
            add_error(
                errors,
                f"Shift row {row_number}: outside planning horizon.",
            )

        actual_duration = int((end - start).total_seconds() // 60)
        if actual_duration != exported_duration:
            add_error(
                errors,
                f"Shift row {row_number}: duration column is "
                f"{exported_duration}, actual duration is {actual_duration}.",
            )

        if actual_duration % interval_minutes != 0:
            add_error(
                errors,
                f"Shift row {row_number}: duration is not 15-minute aligned.",
            )

        if not minimum_shift <= actual_duration <= maximum_shift:
            add_error(
                errors,
                f"Shift row {row_number}: {actual_duration} minutes is "
                f"outside {minimum_shift}-{maximum_shift}.",
            )

        start_minute = start.hour * 60 + start.minute
        if start.second or start.microsecond or start_minute not in permitted_minutes:
            add_error(
                errors,
                f"Shift row {row_number}: start {start} is not permitted.",
            )

        calculated_day = (start.date() - horizon_start.date()).days
        if calculated_day != exported_day:
            add_error(
                errors,
                f"Shift row {row_number}: calendar_start_day is "
                f"{exported_day}, expected {calculated_day}.",
            )

        key = (employee_id, start)
        if key in shift_keys:
            add_error(errors, f"Duplicate shift: employee {employee_id}, {start}.")
        shift_keys.add(key)
        shifts_by_employee[employee_id].append(
            (start, end, actual_duration)
        )

    minimum_rest = shared["minimum_rest_minutes"]
    maximum_consecutive = shared["maximum_consecutive_shifts"]
    minimum_observed_rest: int | None = None
    maximum_observed_consecutive = 0

    for employee_id in sorted(employee_ids, key=int):
        shifts = sorted(shifts_by_employee[employee_id])
        starts_by_date: dict[object, int] = defaultdict(int)

        for start, _end, _duration in shifts:
            starts_by_date[start.date()] += 1

        for date_value, count in starts_by_date.items():
            if count > 1:
                add_error(
                    errors,
                    f"Employee {employee_id} starts {count} shifts on "
                    f"{date_value}.",
                )

        for previous, current in zip(shifts, shifts[1:]):
            rest = int(
                (current[0] - previous[1]).total_seconds() // 60
            )
            minimum_observed_rest = (
                rest
                if minimum_observed_rest is None
                else min(minimum_observed_rest, rest)
            )
            if rest < minimum_rest:
                add_error(
                    errors,
                    f"Employee {employee_id}: only {rest} minutes rest "
                    f"between shifts ending {previous[1]} and starting "
                    f"{current[0]}.",
                )

        horizon_calendar_days = (
            horizon_end.date() - horizon_start.date()
        ).days + 1
        worked = [
            int(
                (horizon_start.date() + timedelta(days=day))
                in starts_by_date
            )
            for day in range(horizon_calendar_days)
        ]

        run = 0
        for flag in worked:
            run = run + 1 if flag else 0
            maximum_observed_consecutive = max(
                maximum_observed_consecutive, run
            )

        window = maximum_consecutive + 1
        for first in range(len(worked) - window + 1):
            if sum(worked[first : first + window]) > maximum_consecutive:
                add_error(
                    errors,
                    f"Employee {employee_id}: more than "
                    f"{maximum_consecutive} shift-start days in a "
                    f"{window}-day window.",
                )

    assignments: dict[tuple[str, datetime], str] = {}
    duplicate_assignments = 0

    for row_number, row in enumerate(assignment_rows, start=2):
        employee_id = row["employee_id"]
        start = parse_datetime(row["interval_start"], "interval_start")
        end = parse_datetime(row["interval_end"], "interval_end")
        task_id = row["task_id"]

        if employee_id not in employee_ids:
            add_error(
                errors,
                f"Assignment row {row_number}: unknown employee "
                f"{employee_id}.",
            )
        if task_id not in task_ids:
            add_error(
                errors,
                f"Assignment row {row_number}: unknown task {task_id}.",
            )
        if end - start != interval_delta:
            add_error(
                errors,
                f"Assignment row {row_number}: interval is not "
                f"{interval_minutes} minutes.",
            )
        offset_seconds = (start - horizon_start).total_seconds()
        if (
            not horizon_start <= start < horizon_end
            or offset_seconds % (interval_minutes * 60) != 0
        ):
            add_error(
                errors,
                f"Assignment row {row_number}: interval is outside or "
                "misaligned with the horizon.",
            )

        key = (employee_id, start)
        if key in assignments:
            duplicate_assignments += 1
            add_error(
                errors,
                f"Employee {employee_id} has multiple activities at {start}.",
            )
        assignments[key] = task_id

    expected_work: set[tuple[str, datetime]] = set()
    assigned_minutes_by_employee: dict[str, int] = defaultdict(int)

    for employee_id, shifts in shifts_by_employee.items():
        for start, end, _duration in shifts:
            current = start
            while current < end:
                expected_work.add((employee_id, current))
                current += interval_delta

    actual_work = set(assignments)
    for employee_id, start in sorted(expected_work - actual_work)[:100]:
        add_error(
            errors,
            f"Missing activity: employee {employee_id} at {start}.",
        )
    for employee_id, start in sorted(actual_work - expected_work)[:100]:
        add_error(
            errors,
            f"Activity outside shift: employee {employee_id} at {start}.",
        )

    for employee_id, _start in actual_work:
        assigned_minutes_by_employee[employee_id] += interval_minutes

    minimum_activity_minutes = min(
        rule["minimum_minutes"]
        for rule in shared["task_lengths"].values()
    )
    minimum_activity_intervals = (
        minimum_activity_minutes // interval_minutes
    )
    shortest_activity_block: int | None = None

    for employee_id in sorted(employee_ids, key=int):
        employee_assignments = sorted(
            (start, task)
            for (current_employee, start), task in assignments.items()
            if current_employee == employee_id
        )
        block_start: datetime | None = None
        block_task: str | None = None
        previous_start: datetime | None = None
        block_length = 0

        def finish_block() -> None:
            nonlocal shortest_activity_block
            if block_length == 0:
                return
            shortest_activity_block = (
                block_length
                if shortest_activity_block is None
                else min(shortest_activity_block, block_length)
            )
            if block_length < minimum_activity_intervals:
                add_error(
                    errors,
                    f"Employee {employee_id}: task {block_task} block "
                    f"starting {block_start} lasts only "
                    f"{block_length * interval_minutes} minutes.",
                )

        for start, task in employee_assignments:
            continues = (
                block_length > 0
                and task == block_task
                and previous_start is not None
                and start == previous_start + interval_delta
            )
            if not continues:
                finish_block()
                block_start = start
                block_task = task
                block_length = 0
            block_length += 1
            previous_start = start
        finish_block()

    workload_export = {
        row["employee_id"]: row for row in workload_rows
    }
    total_assigned_minutes = 0

    for employee_id in sorted(employee_ids, key=int):
        assigned = assigned_minutes_by_employee[employee_id]
        minimum, maximum = workload_limits(data, employee_id)
        total_assigned_minutes += assigned

        if not minimum <= assigned <= maximum:
            add_error(
                errors,
                f"Employee {employee_id}: assigned {assigned} minutes, "
                f"required range is {minimum}-{maximum}.",
            )

        exported = workload_export.get(employee_id)
        if exported is None:
            add_error(
                errors,
                f"employee_workload.csv omits employee {employee_id}.",
            )
        else:
            expected = (minimum, assigned, maximum)
            try:
                actual = (
                    int(exported["minimum_minutes"]),
                    int(exported["assigned_minutes"]),
                    int(exported["maximum_minutes"]),
                )
            except ValueError:
                add_error(
                    errors,
                    f"employee_workload.csv has invalid values for "
                    f"employee {employee_id}.",
                )
            else:
                if actual != expected:
                    add_error(
                        errors,
                        f"employee_workload.csv mismatch for employee "
                        f"{employee_id}: {actual}, expected {expected}.",
                    )

    coverage_lookup = {
        (row.start, row.task_id): row for row in data["coverage"]
    }
    assigned_cover: dict[tuple[datetime, str], int] = defaultdict(int)
    for (_employee_id, start), task_id in assignments.items():
        assigned_cover[(start, task_id)] += 1

    exported_coverage = {
        (
            parse_datetime(row["interval_start"], "interval_start"),
            row["task_id"],
        ): row
        for row in coverage_rows
    }

    objective = 0
    shortage_intervals = 0
    excess_intervals = 0
    total_excess_assignments = 0

    if set(exported_coverage) != set(coverage_lookup):
        add_error(
            errors,
            "coverage_results.csv does not contain exactly the benchmark "
            "interval/task grid.",
        )

    for key, requirement in coverage_lookup.items():
        assigned = assigned_cover[key]
        shortage = max(0, requirement.minimum - assigned)
        excess = max(0, assigned - requirement.preferred_maximum)

        if shortage:
            shortage_intervals += 1
            add_error(
                errors,
                f"Coverage shortage at {key[0]}, task {key[1]}: "
                f"required {requirement.minimum}, assigned {assigned}.",
            )
        if excess:
            excess_intervals += 1
            total_excess_assignments += excess

        if requirement.maximum_function == "quadratic":
            penalty = requirement.maximum_weight * excess * excess
        else:
            penalty = requirement.maximum_weight * excess
        objective += penalty

        exported = exported_coverage.get(key)
        if exported is not None:
            expected_values = (
                requirement.minimum,
                requirement.preferred_maximum,
                assigned,
                excess,
                excess * excess,
                penalty,
            )
            try:
                actual_values = (
                    int(exported["minimum_required"]),
                    int(exported["preferred_maximum"]),
                    int(exported["assigned"]),
                    int(exported["excess"]),
                    int(exported["squared_excess"]),
                    int(exported["weighted_penalty"]),
                )
            except ValueError:
                add_error(
                    errors,
                    f"coverage_results.csv has invalid values at "
                    f"{key[0]}, task {key[1]}.",
                )
            else:
                if actual_values != expected_values:
                    add_error(
                        errors,
                        f"coverage_results.csv mismatch at {key[0]}, "
                        f"task {key[1]}: {actual_values}, expected "
                        f"{expected_values}.",
                    )

    claimed_objective = parse_claimed_objective(
        solution_dir / "solver_summary.txt"
    )
    if claimed_objective is None:
        notes.append("No claimed objective found in solver_summary.txt.")
    elif claimed_objective != objective:
        add_error(
            errors,
            f"Claimed objective is {claimed_objective}, independently "
            f"recalculated objective is {objective}.",
        )

    metrics: dict[str, int | float | str] = {
        "employees": len(employee_ids),
        "shifts": len(shift_rows),
        "activity_assignments": len(assignment_rows),
        "assigned_hours": total_assigned_minutes / 60,
        "coverage_rows": len(coverage_lookup),
        "coverage_shortage_intervals": shortage_intervals,
        "coverage_excess_intervals": excess_intervals,
        "total_excess_15_minute_assignments": total_excess_assignments,
        "minimum_observed_rest_minutes": (
            minimum_observed_rest
            if minimum_observed_rest is not None
            else "not applicable"
        ),
        "maximum_consecutive_shift_start_days": (
            maximum_observed_consecutive
        ),
        "shortest_activity_block_minutes": (
            shortest_activity_block * interval_minutes
            if shortest_activity_block is not None
            else "not applicable"
        ),
        "duplicate_activity_assignments": duplicate_assignments,
        "recalculated_objective": objective,
        "claimed_objective": (
            claimed_objective
            if claimed_objective is not None
            else "not found"
        ),
    }
    return errors, notes, metrics


def build_report(
    errors: list[str],
    notes: list[str],
    metrics: dict[str, int | float | str],
) -> str:
    passed = not errors
    lines = [
        "INDEPENDENT BENCHMARK SOLUTION VERIFICATION",
        "=" * 55,
        f"Overall result: {'PASS' if passed else 'FAIL'}",
        "",
        "RECALCULATED METRICS",
        "-" * 55,
    ]

    for label, value in metrics.items():
        lines.append(f"{label.replace('_', ' ').title()}: {value}")

    lines.extend(
        [
            "",
            "CHECKS PERFORMED",
            "-" * 55,
            "Planning-horizon and 15-minute alignment",
            "Permitted shift starts",
            "Shift duration limits",
            "At most one shift start per employee per calendar day",
            "Minimum 14-hour rest",
            "Maximum five consecutive shift-start days",
            "Employee minimum and maximum workload",
            "Exactly one activity in every worked interval",
            "No activity outside a shift",
            "Minimum one-hour continuous activity blocks",
            "Minimum coverage for every interval and task",
            "Quadratic overstaffing objective",
            "Agreement with all exported CSV totals",
            "Agreement with solver_summary.txt objective",
        ]
    )

    if notes:
        lines.extend(["", "NOTES", "-" * 55])
        lines.extend(f"- {note}" for note in notes)

    lines.extend(["", "ERRORS", "-" * 55])
    if errors:
        lines.extend(f"- {error}" for error in errors)
        if len(errors) >= 250:
            lines.append("- Error display capped at 250 entries.")
    else:
        lines.append("None.")

    return "\n".join(lines) + "\n"


def main() -> None:
    arguments = parse_arguments()
    data = parse_benchmark()
    parser_errors = validate_parsed_data(data)

    if parser_errors:
        print("Benchmark parser validation failed:")
        for error in parser_errors:
            print(f"  - {error}")
        raise SystemExit(2)

    try:
        errors, notes, metrics = verify(data, arguments.solution_dir)
    except (FileNotFoundError, KeyError, ValueError) as error:
        print(f"Verification could not run: {error}")
        raise SystemExit(2) from error

    report = build_report(errors, notes, metrics)
    arguments.report.parent.mkdir(parents=True, exist_ok=True)
    arguments.report.write_text(report, encoding="utf-8")
    print(report, end="")
    print(f"Detailed report: {arguments.report}")

    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
