"""Export a verified benchmark CSV schedule to the official Solution XML format."""

from __future__ import annotations

import argparse
import csv
import re
import xml.etree.ElementTree as ET
from collections import defaultdict
from datetime import datetime
from pathlib import Path


DATETIME_FORMAT = "%Y-%m-%d %H:%M:%S"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Export benchmark_solution CSV files to RosterViewer Solution XML."
    )
    parser.add_argument(
        "--solution-dir",
        type=Path,
        default=Path("data/output/benchmark_solution"),
        help="Directory containing employee_shifts.csv, activity_assignments.csv, "
        "and solver_summary.txt.",
    )
    parser.add_argument(
        "--problem-file",
        default="../../raw/5_7_10_2.ros",
        help="ProblemFile text written inside the XML. It must resolve from the XML "
        "file's directory to the original .ros problem file.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path(
            "data/output/benchmark_solution/5_7_10_2.Solution.generated.xml"
        ),
        help="Output solution XML path.",
    )
    return parser.parse_args()


def read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        raise FileNotFoundError(f"Required file not found: {path}")
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def read_claimed_objective(path: Path) -> int:
    if not path.exists():
        raise FileNotFoundError(f"Required file not found: {path}")
    text = path.read_text(encoding="utf-8")
    match = re.search(r"^Objective value:\s*([0-9]+)\s*$", text, re.MULTILINE)
    if not match:
        raise ValueError(f"Could not find an integer Objective value in {path}")
    return int(match.group(1))


def dt(value: str) -> datetime:
    return datetime.strptime(value, DATETIME_FORMAT)


def build_task_blocks(
    assignments: list[dict[str, str]],
) -> dict[int, list[tuple[datetime, datetime, int]]]:
    by_employee: dict[int, list[tuple[datetime, datetime, int]]] = defaultdict(list)
    for row in assignments:
        employee = int(row["employee_id"])
        start = dt(row["interval_start"])
        end = dt(row["interval_end"])
        task_id = int(row["task_id"])
        if end <= start:
            raise ValueError(f"Invalid assignment interval: {row}")
        by_employee[employee].append((start, end, task_id))

    for employee, rows in by_employee.items():
        rows.sort()
        for previous, current in zip(rows, rows[1:]):
            if current[0] < previous[1]:
                raise ValueError(
                    f"Overlapping activity assignments for employee {employee}"
                )
    return by_employee


def blocks_inside_shift(
    employee: int,
    shift_start: datetime,
    shift_end: datetime,
    assignments: dict[int, list[tuple[datetime, datetime, int]]],
) -> list[tuple[int, int]]:
    intervals = [
        item
        for item in assignments.get(employee, [])
        if shift_start <= item[0] and item[1] <= shift_end
    ]
    intervals.sort()

    if not intervals:
        raise ValueError(
            f"No activity assignments for employee {employee}, shift {shift_start}"
        )
    if intervals[0][0] != shift_start or intervals[-1][1] != shift_end:
        raise ValueError(
            f"Assignments do not cover the full shift for employee {employee}, "
            f"shift {shift_start}"
        )

    blocks: list[tuple[int, int]] = []
    block_task = intervals[0][2]
    block_start = intervals[0][0]
    expected_start = shift_start

    for start, end, task_id in intervals:
        if start != expected_start:
            raise ValueError(
                f"Gap in assignments for employee {employee}, shift {shift_start}"
            )
        if task_id != block_task:
            blocks.append(
                (block_task, int((start - block_start).total_seconds() // 60))
            )
            block_task = task_id
            block_start = start
        expected_start = end

    blocks.append(
        (block_task, int((shift_end - block_start).total_seconds() // 60))
    )
    if sum(length for _, length in blocks) != int(
        (shift_end - shift_start).total_seconds() // 60
    ):
        raise ValueError(f"Task lengths do not equal shift length: {shift_start}")
    return blocks


def indent_xml(root: ET.Element) -> None:
    try:
        ET.indent(root, space="\t")
    except AttributeError:  # pragma: no cover - for older Python versions
        pass


def export_xml(args: argparse.Namespace) -> tuple[int, int, int]:
    shifts_path = args.solution_dir / "employee_shifts.csv"
    assignments_path = args.solution_dir / "activity_assignments.csv"
    summary_path = args.solution_dir / "solver_summary.txt"

    shifts = read_csv(shifts_path)
    raw_assignments = read_csv(assignments_path)
    assignments = build_task_blocks(raw_assignments)
    penalty = read_claimed_objective(summary_path)

    parsed_shifts = []
    for row in shifts:
        employee = int(row["employee_id"])
        start = dt(row["shift_start"])
        end = dt(row["shift_end"])
        day = int(row["calendar_start_day"])
        duration = int(row["duration_minutes"])
        actual_duration = int((end - start).total_seconds() // 60)
        if duration != actual_duration:
            raise ValueError(f"Shift duration mismatch: {row}")
        parsed_shifts.append((employee, start, end, day))
    parsed_shifts.sort(key=lambda item: (item[0], item[1]))

    root = ET.Element(
        "Solution",
        {
            "xmlns:xsi": "http://www.w3.org/2001/XMLSchema-instance",
            "xsi:noNamespaceSchemaLocation": "Solution.xsd",
        },
    )
    ET.SubElement(root, "ProblemFile").text = args.problem_file
    ET.SubElement(root, "Penalty").text = str(penalty)
    ET.SubElement(root, "TimeStamp").text = datetime.now().isoformat(
        timespec="seconds"
    )
    ET.SubElement(root, "Author").text = "Ayman Azad"
    ET.SubElement(root, "Reference").text = (
        "OR-Tools CP-SAT benchmark scheduling study"
    )
    ET.SubElement(root, "Machine").text = "Generated locally with Python and OR-Tools"
    ET.SubElement(root, "SolveTime").text = "0.00:00:00"

    shifts_by_employee: dict[int, list[tuple[datetime, datetime, int]]] = defaultdict(
        list
    )
    for employee, start, end, day in parsed_shifts:
        shifts_by_employee[employee].append((start, end, day))

    task_block_count = 0
    for employee in sorted(shifts_by_employee):
        employee_node = ET.SubElement(root, "Employee", {"ID": str(employee)})
        for start, end, day in shifts_by_employee[employee]:
            shift_node = ET.SubElement(employee_node, "Shift")
            ET.SubElement(shift_node, "Day").text = str(day)
            ET.SubElement(shift_node, "Start").text = start.strftime("%H:%M:%S")

            for task_id, length in blocks_inside_shift(
                employee, start, end, assignments
            ):
                task_node = ET.SubElement(
                    shift_node, "Task", {"WorkLength": str(length)}
                )
                ET.SubElement(task_node, "ID").text = str(task_id)
                ET.SubElement(task_node, "Length").text = str(length)
                task_block_count += 1

    indent_xml(root)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    tree = ET.ElementTree(root)
    with args.output.open("wb") as handle:
        tree.write(handle, encoding="UTF-8", xml_declaration=True)

    # Parse the saved file again to catch malformed output immediately.
    ET.parse(args.output)
    return len(shifts_by_employee), len(parsed_shifts), task_block_count


def main() -> None:
    args = parse_args()
    employees, shifts, blocks = export_xml(args)
    print("=" * 68)
    print("OFFICIAL BENCHMARK SOLUTION XML EXPORT")
    print("=" * 68)
    print(f"Employees exported: {employees}")
    print(f"Shifts exported:    {shifts}")
    print(f"Task blocks:        {blocks}")
    print(f"ProblemFile value:  {args.problem_file}")
    print(f"XML created:        {args.output.resolve()}")
    print()
    print("XML syntax validation: PASS")
    print("Next: open this XML in RosterViewer for official validation.")


if __name__ == "__main__":
    main()
