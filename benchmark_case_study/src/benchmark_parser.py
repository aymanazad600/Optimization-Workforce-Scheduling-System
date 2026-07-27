"""
Parser for the official multi-activity, multi-day shift scheduling
benchmark instance 5_7_10_2.

This module reads the original XML without modifying or simplifying it.
"""

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import xml.etree.ElementTree as ET


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INSTANCE_PATH = PROJECT_ROOT / "data" / "raw" / "5_7_10_2.xml"


@dataclass
class Employee:
    employee_id: str
    contract_ids: list[str]


@dataclass
class CoverageRequirement:
    start: datetime
    end: datetime
    task_id: str
    minimum: int
    minimum_weight: int
    preferred_maximum: int
    maximum_weight: int
    maximum_function: str


def required_text(parent: ET.Element, path: str) -> str:
    """Return required XML text or raise a clear error."""
    element = parent.find(path)

    if element is None or element.text is None:
        raise ValueError(f"Missing required XML element: {path}")

    return element.text.strip()


def optional_text(
    parent: ET.Element,
    path: str,
    default: str | None = None,
) -> str | None:
    """Return optional XML text."""
    element = parent.find(path)

    if element is None or element.text is None:
        return default

    return element.text.strip()


def parse_datetime(value: str) -> datetime:
    """Convert an ISO benchmark timestamp into a Python datetime."""
    return datetime.fromisoformat(value)


def parse_tasks(root: ET.Element) -> dict[str, dict]:
    tasks = {}

    for task_element in root.findall("./Tasks/Task"):
        task_id = task_element.get("ID")

        if task_id is None:
            raise ValueError("A Task element is missing its ID attribute.")

        tasks[task_id] = {
            "task_id": task_id,
            "label": required_text(task_element, "Label"),
            "color": optional_text(task_element, "Color"),
        }

    return tasks


def parse_employees(root: ET.Element) -> dict[str, Employee]:
    employees = {}

    for employee_element in root.findall("./Employees/Employee"):
        employee_id = employee_element.get("ID")

        if employee_id is None:
            raise ValueError("An Employee element is missing its ID attribute.")

        contract_ids = [
            element.text.strip()
            for element in employee_element.findall("ContractID")
            if element.text
        ]

        employees[employee_id] = Employee(
            employee_id=employee_id,
            contract_ids=contract_ids,
        )

    return employees


def parse_time_ranges(
    parent: ET.Element,
    section_name: str,
) -> list[dict[str, str | None]]:
    """Read Min/Max time ranges such as permitted shift-start windows."""
    ranges = []

    section = parent.find(section_name)

    if section is None:
        return ranges

    for range_element in section.findall("Range"):
        ranges.append(
            {
                "minimum": optional_text(range_element, "Min"),
                "maximum": optional_text(range_element, "Max"),
            }
        )

    return ranges

def parse_task_lengths(
    contract_element: ET.Element,
) -> dict[str, dict]:
    """Parse minimum continuous duration rules for each task."""
    task_lengths = {}

    task_lengths_element = contract_element.find("TaskLengths")

    if task_lengths_element is None:
        return task_lengths

    for minimum_element in task_lengths_element.findall("Min"):
        task_id = optional_text(minimum_element, "Task")
        length = optional_text(minimum_element, "Length")
        weight = optional_text(minimum_element, "Weight")

        if task_id is None or length is None:
            raise ValueError(
                "A task-length rule is missing Task or Length."
            )

        task_lengths[task_id] = {
            "minimum_minutes": int(length),
            "weight": int(weight) if weight is not None else 0,
        }

    return task_lengths

def parse_contracts(root: ET.Element) -> dict[str, dict]:
    """
    Parse every contract.

    The benchmark contains a shared 'All' contract and individual
    employee contracts.
    """
    contracts = {}

    for contract_element in root.findall("./Contracts/Contract"):
        contract_id = contract_element.get("ID")

        if contract_id is None:
            raise ValueError("A Contract element is missing its ID attribute.")

        workload = contract_element.find("Workload/TimeUnits")

        minimum_total_minutes = None
        minimum_total_weight = None
        minimum_total_function = None

        maximum_total_minutes = None
        maximum_total_weight = None
        maximum_total_function = None

        if workload is not None:
            minimum_value = optional_text(workload, "Min/Count")
            minimum_weight_element = workload.find("Min/Weight")

            maximum_value = optional_text(workload, "Max/Count")
            maximum_weight_element = workload.find("Max/Weight")

            if minimum_value is not None:
                minimum_total_minutes = int(minimum_value)

            if minimum_weight_element is not None:
                if minimum_weight_element.text is not None:
                    minimum_total_weight = int(
                        minimum_weight_element.text.strip()
                    )

                minimum_total_function = (
                    minimum_weight_element.get("function")
                )

            if maximum_value is not None:
                maximum_total_minutes = int(maximum_value)

            if maximum_weight_element is not None:
                if maximum_weight_element.text is not None:
                    maximum_total_weight = int(
                        maximum_weight_element.text.strip()
                    )

                maximum_total_function = (
                    maximum_weight_element.get("function")
                )
        max_sequence = contract_element.find("MaxSeq")

        maximum_consecutive_shifts = None
        maximum_consecutive_weight = None
        maximum_consecutive_shift_type = None

        if max_sequence is not None:
            value = max_sequence.get("value")
            weight = max_sequence.get("weight")
            shift_type = max_sequence.get("shift")

            if value is not None:
                maximum_consecutive_shifts = int(value)

            if weight is not None:
                maximum_consecutive_weight = int(weight)

            if shift_type is not None:
                maximum_consecutive_shift_type = shift_type

        minimum_rest = optional_text(contract_element, "MinRestTime")

        shift_minimum = optional_text(
            contract_element,
            "ShiftLengths/Min/Length",
        )
        shift_maximum = optional_text(
            contract_element,
            "ShiftLengths/Max/Length",
        )

        shift_minimum_weight_element = contract_element.find(
            "ShiftLengths/Min/Weight"
        )
        shift_maximum_weight_element = contract_element.find(
            "ShiftLengths/Max/Weight"
        )

        minimum_shift_weight = None
        minimum_shift_function = None
        maximum_shift_weight = None
        maximum_shift_function = None

        if shift_minimum_weight_element is not None:
            if shift_minimum_weight_element.text is not None:
                minimum_shift_weight = int(
                    shift_minimum_weight_element.text.strip()
                )

            minimum_shift_function = (
                shift_minimum_weight_element.get("function")
            )

        if shift_maximum_weight_element is not None:
            if shift_maximum_weight_element.text is not None:
                maximum_shift_weight = int(
                    shift_maximum_weight_element.text.strip()
                )

            maximum_shift_function = (
                shift_maximum_weight_element.get("function")
            )

        contracts[contract_id] = {
            "contract_id": contract_id,
            "minimum_rest_minutes": (
                int(minimum_rest) if minimum_rest is not None else None
            ),
            "maximum_consecutive_shifts": maximum_consecutive_shifts,
            "maximum_consecutive_weight": maximum_consecutive_weight,
            "maximum_consecutive_shift_type": (
                maximum_consecutive_shift_type
            ),
            "minimum_shift_minutes": (
                int(shift_minimum) if shift_minimum is not None else None
            ),
            "minimum_shift_weight": minimum_shift_weight,
            "minimum_shift_function": minimum_shift_function,
            "maximum_shift_minutes": (
                int(shift_maximum) if shift_maximum is not None else None
            ),
            "maximum_shift_weight": maximum_shift_weight,
            "maximum_shift_function": maximum_shift_function,
            "minimum_total_minutes": minimum_total_minutes,
            "minimum_total_weight": minimum_total_weight,
            "minimum_total_function": minimum_total_function,
            "maximum_total_minutes": maximum_total_minutes,
            "maximum_total_weight": maximum_total_weight,
            "maximum_total_function": maximum_total_function,
            "shift_start_ranges": parse_time_ranges(
                contract_element,
                "ShiftStartTimes",
            ),
            "task_lengths": parse_task_lengths(contract_element),
        }

    return contracts


def parse_coverage(root: ET.Element) -> list[CoverageRequirement]:
    coverage_requirements = []

    for coverage_element in root.findall(
        "./CoverRequirements/Cov"
    ):
        start_value = coverage_element.get("start")
        end_value = coverage_element.get("end")
        task_id = coverage_element.get("task")

        if start_value is None or end_value is None or task_id is None:
            raise ValueError(
                "A Cov element is missing start, end, or task."
            )

        minimum_element = coverage_element.find("Min")
        maximum_element = coverage_element.find("Max")

        if minimum_element is None or maximum_element is None:
            raise ValueError(
                "A coverage requirement is missing Min or Max."
            )

        minimum_text = minimum_element.text
        maximum_text = maximum_element.text

        if minimum_text is None or maximum_text is None:
            raise ValueError(
                "A coverage Min or Max element has no value."
            )

        coverage_requirements.append(
            CoverageRequirement(
                start=parse_datetime(start_value),
                end=parse_datetime(end_value),
                task_id=task_id,
                minimum=int(minimum_text.strip()),
                minimum_weight=int(
                    minimum_element.get("weight", "0")
                ),
                preferred_maximum=int(maximum_text.strip()),
                maximum_weight=int(
                    maximum_element.get("weight", "0")
                ),
                maximum_function=maximum_element.get(
                    "function",
                    "linear",
                ),
            )
        )

    return coverage_requirements


def parse_benchmark(
    instance_path: Path = DEFAULT_INSTANCE_PATH,
) -> dict:
    """Parse the complete benchmark instance."""
    if not instance_path.exists():
        raise FileNotFoundError(
            f"Benchmark XML file not found: {instance_path}"
        )

    tree = ET.parse(instance_path)
    root = tree.getroot()

    if root.tag != "SchedulingHorizon":
        raise ValueError(
            f"Unexpected root element: {root.tag}"
        )

    start_date = datetime.fromisoformat(
        required_text(root, "StartDate")
    ).date()

    end_date = datetime.fromisoformat(
        required_text(root, "EndDate")
    ).date()

    interval_length = int(
        required_text(root, "IntervalLength")
    )

    tasks = parse_tasks(root)
    employees = parse_employees(root)
    contracts = parse_contracts(root)
    coverage = parse_coverage(root)

    return {
        "source_file": instance_path,
        "start_date": start_date,
        "end_date": end_date,
        "interval_length_minutes": interval_length,
        "tasks": tasks,
        "employees": employees,
        "contracts": contracts,
        "coverage": coverage,
    }


def validate_parsed_data(data: dict) -> list[str]:
    """Perform initial structural validation."""
    errors = []

    horizon_days = (
        data["end_date"] - data["start_date"]
    ).days

    expected_intervals = (
        horizon_days * 24 * 60
    ) // data["interval_length_minutes"]

    expected_coverage_rows = (
        expected_intervals * len(data["tasks"])
    )

    if horizon_days != 7:
        errors.append(
            f"Expected 7 horizon days, found {horizon_days}."
        )

    if data["interval_length_minutes"] != 15:
        errors.append(
            "Expected a 15-minute interval length."
        )

    if len(data["tasks"]) != 2:
        errors.append(
            f"Expected 2 tasks, found {len(data['tasks'])}."
        )

    if len(data["employees"]) != 10:
        errors.append(
            "Expected 10 employees, "
            f"found {len(data['employees'])}."
        )

    if len(data["coverage"]) != expected_coverage_rows:
        errors.append(
            f"Expected {expected_coverage_rows} coverage rows, "
            f"found {len(data['coverage'])}."
        )

    for employee in data["employees"].values():
        for contract_id in employee.contract_ids:
            if contract_id not in data["contracts"]:
                errors.append(
                    f"Employee {employee.employee_id} references "
                    f"missing contract {contract_id}."
                )

    for requirement in data["coverage"]:
        duration_minutes = int(
            (
                requirement.end - requirement.start
            ).total_seconds()
            // 60
        )

        if duration_minutes != data["interval_length_minutes"]:
            errors.append(
                "Coverage interval has an unexpected duration: "
                f"{requirement.start} to {requirement.end}."
            )

        if requirement.task_id not in data["tasks"]:
            errors.append(
                f"Coverage references unknown task "
                f"{requirement.task_id}."
            )

    return errors


def print_summary(data: dict) -> None:
    """Print a readable summary of parsed benchmark data."""
    horizon_days = (
        data["end_date"] - data["start_date"]
    ).days

    coverage = data["coverage"]

    print("=" * 60)
    print("BENCHMARK INSTANCE PARSED")
    print("=" * 60)
    print(f"Source file: {data['source_file'].name}")
    print(f"Start date: {data['start_date']}")
    print(f"End date: {data['end_date']}")
    print(f"Horizon days: {horizon_days}")
    print(
        "Interval length: "
        f"{data['interval_length_minutes']} minutes"
    )
    print(f"Tasks: {len(data['tasks'])}")
    print(f"Employees: {len(data['employees'])}")
    print(f"Contracts: {len(data['contracts'])}")
    print(f"Coverage rows: {len(coverage)}")

    print("\nTasks:")
    for task in data["tasks"].values():
        print(
            f"  Task {task['task_id']}: "
            f"label={task['label']}, color={task['color']}"
        )

    print("\nEmployee contracts:")
    for employee in data["employees"].values():
        print(
            f"  Employee {employee.employee_id}: "
            f"{', '.join(employee.contract_ids)}"
        )

    print("\nIndividual workload limits:")
    for contract_id, contract in data["contracts"].items():
        minimum = contract["minimum_total_minutes"]
        maximum = contract["maximum_total_minutes"]

        if minimum is not None or maximum is not None:
            print(
                f"  Contract {contract_id}: "
                f"minimum={minimum}, maximum={maximum} minutes"
            )

    common_contract = data["contracts"].get("All")

    if common_contract:
        print("\nShared contract rules:")
        print(
            "  Minimum rest: "
            f"{common_contract['minimum_rest_minutes']} minutes"
        )
        print(
            "  Shift length: "
            f"{common_contract['minimum_shift_minutes']}–"
            f"{common_contract['maximum_shift_minutes']} minutes"
        )
        print(
            "  Maximum consecutive shifts: "
            f"{common_contract['maximum_consecutive_shifts']}"
        )
        print("  Permitted shift-start ranges:")

        for time_range in common_contract["shift_start_ranges"]:
            print(
                f"    {time_range['minimum']} to "
                f"{time_range['maximum']}"
            )

    print("\nFirst coverage requirement:")
    first = coverage[0]
    print(
        f"  {first.start} to {first.end}, "
        f"task={first.task_id}, "
        f"minimum={first.minimum}, "
        f"preferred maximum={first.preferred_maximum}"
    )


def main() -> None:
    data = parse_benchmark()
    print_summary(data)

    errors = validate_parsed_data(data)

    print("\n" + "=" * 60)
    print("INITIAL VALIDATION")
    print("=" * 60)

    if errors:
        print(f"FAILED — {len(errors)} problem(s) found:")

        for error in errors[:20]:
            print(f"  - {error}")

        if len(errors) > 20:
            print(
                f"  ...and {len(errors) - 20} additional errors."
            )

        raise SystemExit(1)

    print("PASSED — parsed benchmark structure is consistent.")
    print("Expected coverage rows: 672 intervals × 2 tasks = 1,344")


if __name__ == "__main__":
    main()