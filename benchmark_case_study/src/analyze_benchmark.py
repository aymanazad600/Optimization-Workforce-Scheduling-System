"""Demand and capacity analysis for benchmark instance 5_7_10_2."""

from collections import defaultdict
import csv
from pathlib import Path

from benchmark_parser import parse_benchmark, validate_parsed_data


PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = PROJECT_ROOT / "data" / "output" / "benchmark_analysis"


def write_csv(path: Path, fieldnames: list[str], rows: list[dict]) -> None:
    """Write rows to a CSV file with a header."""
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def analyze_demand(data: dict) -> dict:
    """Calculate demand totals, daily/task summaries, and peak intervals."""
    interval_minutes = data["interval_length_minutes"]
    interval_hours = interval_minutes / 60

    daily_task = defaultdict(
        lambda: {
            "minimum_staff_intervals": 0,
            "preferred_staff_intervals": 0,
        }
    )
    interval_totals = defaultdict(
        lambda: {
            "minimum_staff": 0,
            "preferred_staff": 0,
        }
    )

    total_minimum_staff_intervals = 0
    total_preferred_staff_intervals = 0

    for row in data["coverage"]:
        day = row.start.date().isoformat()
        daily_key = (day, row.task_id)

        daily_task[daily_key]["minimum_staff_intervals"] += row.minimum
        daily_task[daily_key]["preferred_staff_intervals"] += (
            row.preferred_maximum
        )

        interval_key = (row.start, row.end)
        interval_totals[interval_key]["minimum_staff"] += row.minimum
        interval_totals[interval_key]["preferred_staff"] += (
            row.preferred_maximum
        )

        total_minimum_staff_intervals += row.minimum
        total_preferred_staff_intervals += row.preferred_maximum

    demand_rows = []

    for (day, task_id), values in sorted(daily_task.items()):
        minimum_hours = (
            values["minimum_staff_intervals"] * interval_hours
        )
        preferred_hours = (
            values["preferred_staff_intervals"] * interval_hours
        )

        demand_rows.append(
            {
                "date": day,
                "task_id": task_id,
                "task_label": data["tasks"][task_id]["label"],
                "minimum_staff_hours": round(minimum_hours, 2),
                "preferred_staff_hours": round(preferred_hours, 2),
                "hours_between_minimum_and_preferred": round(
                    preferred_hours - minimum_hours,
                    2,
                ),
            }
        )

    maximum_minimum_staff = max(
        values["minimum_staff"] for values in interval_totals.values()
    )
    maximum_preferred_staff = max(
        values["preferred_staff"] for values in interval_totals.values()
    )

    peak_rows = []

    for (start, end), values in sorted(interval_totals.items()):
        if (
            values["minimum_staff"] == maximum_minimum_staff
            or values["preferred_staff"] == maximum_preferred_staff
        ):
            peak_rows.append(
                {
                    "start": start.isoformat(sep=" "),
                    "end": end.isoformat(sep=" "),
                    "minimum_staff": values["minimum_staff"],
                    "preferred_staff": values["preferred_staff"],
                    "is_peak_minimum": (
                        values["minimum_staff"] == maximum_minimum_staff
                    ),
                    "is_peak_preferred": (
                        values["preferred_staff"]
                        == maximum_preferred_staff
                    ),
                }
            )

    return {
        "total_minimum_staff_hours": round(
            total_minimum_staff_intervals * interval_hours,
            2,
        ),
        "total_preferred_staff_hours": round(
            total_preferred_staff_intervals * interval_hours,
            2,
        ),
        "maximum_minimum_staff": maximum_minimum_staff,
        "maximum_preferred_staff": maximum_preferred_staff,
        "daily_task_rows": demand_rows,
        "peak_rows": peak_rows,
    }


def analyze_capacity(data: dict) -> dict:
    """Calculate employee minimum and maximum workload capacity."""
    employee_rows = []
    total_minimum_minutes = 0
    total_maximum_minutes = 0

    for employee_id, employee in sorted(
        data["employees"].items(),
        key=lambda item: int(item[0]),
    ):
        individual_contract_ids = [
            contract_id
            for contract_id in employee.contract_ids
            if contract_id != "All"
        ]

        if len(individual_contract_ids) != 1:
            raise ValueError(
                f"Employee {employee_id} must have exactly one "
                "individual workload contract."
            )

        contract_id = individual_contract_ids[0]
        contract = data["contracts"][contract_id]
        minimum_minutes = contract["minimum_total_minutes"]
        maximum_minutes = contract["maximum_total_minutes"]

        if minimum_minutes is None or maximum_minutes is None:
            raise ValueError(
                f"Contract {contract_id} is missing workload limits."
            )

        total_minimum_minutes += minimum_minutes
        total_maximum_minutes += maximum_minutes

        employee_rows.append(
            {
                "employee_id": employee_id,
                "contract_id": contract_id,
                "minimum_workload_minutes": minimum_minutes,
                "minimum_workload_hours": round(
                    minimum_minutes / 60,
                    2,
                ),
                "maximum_workload_minutes": maximum_minutes,
                "maximum_workload_hours": round(
                    maximum_minutes / 60,
                    2,
                ),
                "workload_flexibility_hours": round(
                    (maximum_minutes - minimum_minutes) / 60,
                    2,
                ),
            }
        )

    return {
        "total_minimum_workload_hours": round(
            total_minimum_minutes / 60,
            2,
        ),
        "total_maximum_workload_hours": round(
            total_maximum_minutes / 60,
            2,
        ),
        "employee_rows": employee_rows,
    }


def build_summary_rows(demand: dict, capacity: dict) -> list[dict]:
    """Build a compact summary table for reporting."""
    minimum_demand = demand["total_minimum_staff_hours"]
    preferred_demand = demand["total_preferred_staff_hours"]
    minimum_capacity = capacity["total_minimum_workload_hours"]
    maximum_capacity = capacity["total_maximum_workload_hours"]

    return [
        {"metric": "Total minimum demand hours", "value": minimum_demand},
        {
            "metric": "Total preferred demand hours",
            "value": preferred_demand,
        },
        {
            "metric": "Total employee minimum workload hours",
            "value": minimum_capacity,
        },
        {
            "metric": "Total employee maximum workload hours",
            "value": maximum_capacity,
        },
        {
            "metric": "Maximum capacity minus minimum demand hours",
            "value": round(maximum_capacity - minimum_demand, 2),
        },
        {
            "metric": "Maximum capacity minus preferred demand hours",
            "value": round(maximum_capacity - preferred_demand, 2),
        },
        {
            "metric": "Minimum demand minus minimum workload hours",
            "value": round(minimum_demand - minimum_capacity, 2),
        },
        {
            "metric": "Peak simultaneous minimum staff",
            "value": demand["maximum_minimum_staff"],
        },
        {
            "metric": "Peak simultaneous preferred staff",
            "value": demand["maximum_preferred_staff"],
        },
    ]


def print_results(demand: dict, capacity: dict) -> None:
    """Print the main findings and cautious aggregate interpretation."""
    minimum_demand = demand["total_minimum_staff_hours"]
    preferred_demand = demand["total_preferred_staff_hours"]
    minimum_capacity = capacity["total_minimum_workload_hours"]
    maximum_capacity = capacity["total_maximum_workload_hours"]

    print("=" * 68)
    print("BENCHMARK DEMAND AND CAPACITY ANALYSIS")
    print("=" * 68)
    print(f"Minimum coverage demand:       {minimum_demand:,.2f} hours")
    print(f"Preferred coverage demand:     {preferred_demand:,.2f} hours")
    print(f"Employee minimum workload:     {minimum_capacity:,.2f} hours")
    print(f"Employee maximum capacity:     {maximum_capacity:,.2f} hours")
    print(
        "Peak simultaneous staff:      "
        f"{demand['maximum_minimum_staff']} minimum / "
        f"{demand['maximum_preferred_staff']} preferred"
    )

    print("\nAGGREGATE CAPACITY SCREEN")

    if minimum_demand > maximum_capacity:
        print(
            "FAIL — minimum coverage demand exceeds total employee "
            "maximum workload."
        )
    else:
        print(
            "PASS — total maximum workload is large enough for minimum "
            "coverage demand."
        )

    if preferred_demand > maximum_capacity:
        print(
            "Preferred coverage cannot be fully reached within aggregate "
            "maximum workload."
        )
    else:
        print(
            "Preferred coverage fits within aggregate maximum workload."
        )

    if minimum_capacity > preferred_demand:
        print(
            "Warning — employee minimum workloads exceed preferred demand."
        )
    elif minimum_capacity > minimum_demand:
        print(
            "Employee minimum workloads require some staffing above the "
            "minimum coverage level."
        )
    else:
        print(
            "Minimum coverage provides enough aggregate work to satisfy "
            "employee minimum workloads."
        )

    print(
        "\nImportant: this is not a proof of scheduling feasibility. "
        "The optimizer must still enforce shift construction, rest, "
        "start-time, task-continuity, and consecutive-shift rules."
    )


def main() -> None:
    data = parse_benchmark()
    errors = validate_parsed_data(data)

    if errors:
        raise ValueError(
            "Parsed benchmark validation failed:\n- "
            + "\n- ".join(errors)
        )

    demand = analyze_demand(data)
    capacity = analyze_capacity(data)
    summary_rows = build_summary_rows(demand, capacity)

    write_csv(
        OUTPUT_DIR / "benchmark_summary.csv",
        ["metric", "value"],
        summary_rows,
    )
    write_csv(
        OUTPUT_DIR / "demand_by_day_and_task.csv",
        [
            "date",
            "task_id",
            "task_label",
            "minimum_staff_hours",
            "preferred_staff_hours",
            "hours_between_minimum_and_preferred",
        ],
        demand["daily_task_rows"],
    )
    write_csv(
        OUTPUT_DIR / "employee_capacity.csv",
        [
            "employee_id",
            "contract_id",
            "minimum_workload_minutes",
            "minimum_workload_hours",
            "maximum_workload_minutes",
            "maximum_workload_hours",
            "workload_flexibility_hours",
        ],
        capacity["employee_rows"],
    )
    write_csv(
        OUTPUT_DIR / "peak_intervals.csv",
        [
            "start",
            "end",
            "minimum_staff",
            "preferred_staff",
            "is_peak_minimum",
            "is_peak_preferred",
        ],
        demand["peak_rows"],
    )

    print_results(demand, capacity)
    print("\nCSV FILES CREATED")

    for path in sorted(OUTPUT_DIR.glob("*.csv")):
        print(f"  {path.relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    main()