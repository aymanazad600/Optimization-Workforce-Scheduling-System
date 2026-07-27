"""Automated tests for the official benchmark XML parser."""

from datetime import datetime

from src.benchmark_parser import (
    parse_benchmark,
    validate_parsed_data,
)


def test_basic_instance_dimensions():
    data = parse_benchmark()

    assert data["start_date"].isoformat() == "2018-01-01"
    assert data["end_date"].isoformat() == "2018-01-08"
    assert data["interval_length_minutes"] == 15

    assert len(data["tasks"]) == 2
    assert len(data["employees"]) == 10
    assert len(data["contracts"]) == 11
    assert len(data["coverage"]) == 1344


def test_employee_contract_references():
    data = parse_benchmark()

    for employee_id, employee in data["employees"].items():
        assert employee_id in employee.contract_ids
        assert "All" in employee.contract_ids

        for contract_id in employee.contract_ids:
            assert contract_id in data["contracts"]


def test_shared_contract_rules():
    data = parse_benchmark()
    shared_contract = data["contracts"]["All"]

    assert shared_contract["minimum_rest_minutes"] == 840
    assert shared_contract["minimum_shift_minutes"] == 360
    assert shared_contract["maximum_shift_minutes"] == 600
    assert shared_contract["maximum_consecutive_shifts"] == 5

    assert len(shared_contract["shift_start_ranges"]) == 4


def test_individual_workload_limits():
    data = parse_benchmark()

    expected_limits = {
        "1": (2100, 2400),
        "2": (2160, 2400),
        "3": (2160, 2400),
        "4": (2040, 2400),
        "5": (1140, 1200),
        "6": (1920, 2400),
        "7": (2040, 2400),
        "8": (1080, 2400),
        "9": (1440, 2400),
        "10": (2040, 2400),
    }

    for contract_id, expected in expected_limits.items():
        contract = data["contracts"][contract_id]

        actual = (
            contract["minimum_total_minutes"],
            contract["maximum_total_minutes"],
        )

        assert actual == expected


def test_coverage_interval_boundaries():
    data = parse_benchmark()
    coverage = data["coverage"]

    earliest_start = min(row.start for row in coverage)
    latest_end = max(row.end for row in coverage)

    assert earliest_start == datetime(2018, 1, 1, 6, 0)
    assert latest_end == datetime(2018, 1, 8, 6, 0)

    for row in coverage:
        duration = int(
            (row.end - row.start).total_seconds() // 60
        )
        assert duration == 15


def test_every_interval_has_both_tasks():
    data = parse_benchmark()

    tasks_by_interval = {}

    for row in data["coverage"]:
        key = (row.start, row.end)
        tasks_by_interval.setdefault(key, set()).add(row.task_id)

    assert len(tasks_by_interval) == 672

    for task_ids in tasks_by_interval.values():
        assert task_ids == {"1", "2"}


def test_no_duplicate_coverage_records():
    data = parse_benchmark()

    keys = [
        (row.start, row.end, row.task_id)
        for row in data["coverage"]
    ]

    assert len(keys) == len(set(keys))


def test_coverage_values_are_valid():
    data = parse_benchmark()

    for row in data["coverage"]:
        assert row.minimum >= 0
        assert row.preferred_maximum >= 0
        assert row.preferred_maximum >= row.minimum
        assert row.minimum_weight >= 0
        assert row.maximum_weight >= 0


def test_parser_validation_passes():
    data = parse_benchmark()
    errors = validate_parsed_data(data)

    assert errors == []


def test_shared_task_length_rules():
    data = parse_benchmark()
    task_lengths = data["contracts"]["All"]["task_lengths"]

    assert set(task_lengths) == {"1", "2"}

    assert task_lengths["1"] == {
        "minimum_minutes": 60,
        "weight": 10000,
    }

    assert task_lengths["2"] == {
        "minimum_minutes": 60,
        "weight": 10000,
    }

    interval_length = data["interval_length_minutes"]

    assert task_lengths["1"]["minimum_minutes"] // interval_length == 4
    assert task_lengths["2"]["minimum_minutes"] // interval_length == 4


def test_workload_penalty_details():
    data = parse_benchmark()

    for contract_id in map(str, range(1, 11)):
        contract = data["contracts"][contract_id]

        assert contract["minimum_total_weight"] == 100000
        assert contract["minimum_total_function"] is None
        assert contract["maximum_total_weight"] == 10000
        assert contract["maximum_total_function"] is None


def test_shift_length_penalty_details():
    data = parse_benchmark()
    shared_contract = data["contracts"]["All"]

    assert shared_contract["minimum_shift_minutes"] == 360
    assert shared_contract["minimum_shift_weight"] == 1000
    assert shared_contract["minimum_shift_function"] == "quadratic"

    assert shared_contract["maximum_shift_minutes"] == 600
    assert shared_contract["maximum_shift_weight"] == 1000
    assert shared_contract["maximum_shift_function"] == "quadratic"


def test_maximum_consecutive_shift_details():
    data = parse_benchmark()
    shared_contract = data["contracts"]["All"]

    assert shared_contract["maximum_consecutive_shifts"] == 5
    assert shared_contract["maximum_consecutive_weight"] == 1000000
    assert shared_contract["maximum_consecutive_shift_type"] == "$"


def test_exact_shift_start_ranges():
    data = parse_benchmark()
    shared_contract = data["contracts"]["All"]

    assert shared_contract["shift_start_ranges"] == [
        {"minimum": "06:00", "maximum": "10:00"},
        {"minimum": "14:00", "maximum": "18:00"},
        {"minimum": "20:00", "maximum": "23:45"},
        {"minimum": "00:00", "maximum": "00:00"},
    ]