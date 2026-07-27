from pathlib import Path
import pandas as pd


def clean_lines(file_path):
    """
    Read a benchmark text file and remove:
    - blank lines
    - comment lines starting with #
    """
    lines = Path(file_path).read_text(encoding="utf-8").splitlines()

    cleaned = []
    for line in lines:
        line = line.strip()

        if not line:
            continue

        if line.startswith("#"):
            continue

        cleaned.append(line)

    return cleaned


def split_sections(lines):
    """
    Split the benchmark file into named sections.

    Example sections:
    SECTION_HORIZON
    SECTION_TASKS
    SECTION_STAFF
    SECTION_COVER
    """
    sections = {}
    current_section = None

    for line in lines:
        if line.startswith("SECTION_"):
            current_section = line
            sections[current_section] = []
        else:
            if current_section is None:
                raise ValueError(f"Data found before any section: {line}")

            sections[current_section].append(line)

    return sections


def parse_benchmark_instance(file_path):
    """
    Parse one multi-activity benchmark instance file.

    Returns:
    - summary dictionary
    - staff dataframe
    - cover dataframe
    """
    file_path = Path(file_path)

    lines = clean_lines(file_path)
    sections = split_sections(lines)

    required_sections = {
        "SECTION_HORIZON",
        "SECTION_TASKS",
        "SECTION_STAFF",
        "SECTION_COVER",
    }

    missing_sections = required_sections - set(sections.keys())

    if missing_sections:
        raise ValueError(f"Missing required sections: {missing_sections}")

    # -------------------------
    # Parse horizon
    # -------------------------
    horizon_days = int(sections["SECTION_HORIZON"][0])

    # -------------------------
    # Parse number of tasks
    # -------------------------
    num_tasks = int(sections["SECTION_TASKS"][0])

    # -------------------------
    # Parse staff data
    # -------------------------
    staff_rows = []

    for row in sections["SECTION_STAFF"]:
        employee_id, min_total_minutes, max_total_minutes = row.split(",")

        staff_rows.append(
            {
                "employee_id": int(employee_id),
                "min_total_minutes": int(min_total_minutes),
                "max_total_minutes": int(max_total_minutes),
                "min_total_hours": int(min_total_minutes) / 60,
                "max_total_hours": int(max_total_minutes) / 60,
            }
        )

    staff_df = pd.DataFrame(staff_rows)

    # -------------------------
    # Parse cover data
    # -------------------------
    cover_rows = []

    for row in sections["SECTION_COVER"]:
        day, time_range, task_id, min_cover, max_cover = row.split(",")

        interval_start, interval_end = time_range.split("-")

        cover_rows.append(
            {
                "day": int(day),
                "interval_start": interval_start,
                "interval_end": interval_end,
                "task_id": int(task_id),
                "min_cover": int(min_cover),
                "max_cover": int(max_cover),
            }
        )

    cover_df = pd.DataFrame(cover_rows)

    # -------------------------
    # Validation checks
    # -------------------------
    expected_cover_rows = horizon_days * 96 * num_tasks
    actual_cover_rows = len(cover_df)

    total_min_cover_intervals = int(cover_df["min_cover"].sum())
    total_max_cover_intervals = int(cover_df["max_cover"].sum())

    # Each interval is 15 minutes = 0.25 hours
    total_min_cover_hours = total_min_cover_intervals * 0.25
    total_max_cover_hours = total_max_cover_intervals * 0.25

    summary = {
        "file_name": file_path.name,
        "horizon_days": horizon_days,
        "num_tasks": num_tasks,
        "num_staff": len(staff_df),
        "cover_rows": actual_cover_rows,
        "expected_cover_rows": expected_cover_rows,
        "cover_rows_match_expected": actual_cover_rows == expected_cover_rows,
        "total_min_cover_intervals": total_min_cover_intervals,
        "total_max_cover_intervals": total_max_cover_intervals,
        "total_min_cover_hours": total_min_cover_hours,
        "total_max_cover_hours": total_max_cover_hours,
    }

    return {
        "summary": summary,
        "staff": staff_df,
        "cover": cover_df,
    }


def save_parsed_instance(input_file, output_folder):
    """
    Parse one benchmark file and save:
    - staff CSV
    - cover CSV
    - summary CSV
    """
    input_file = Path(input_file)
    output_folder = Path(output_folder)

    output_folder.mkdir(parents=True, exist_ok=True)

    parsed = parse_benchmark_instance(input_file)

    instance_name = input_file.stem

    staff_output = output_folder / f"{instance_name}_staff.csv"
    cover_output = output_folder / f"{instance_name}_cover.csv"
    summary_output = output_folder / f"{instance_name}_summary.csv"

    parsed["staff"].to_csv(staff_output, index=False)
    parsed["cover"].to_csv(cover_output, index=False)

    summary_df = pd.DataFrame([parsed["summary"]])
    summary_df.to_csv(summary_output, index=False)

    return parsed


def main():
    raw_folder = Path("data/benchmarks/raw")
    processed_folder = Path("data/benchmarks/processed")

    benchmark_files = [
        raw_folder / "5_7_10_2.txt",
        raw_folder / "15_7_30_4.txt",
    ]

    for benchmark_file in benchmark_files:
        if not benchmark_file.exists():
            raise FileNotFoundError(f"File not found: {benchmark_file}")

        parsed = save_parsed_instance(
            input_file=benchmark_file,
            output_folder=processed_folder,
        )

        print("\n" + "=" * 60)
        print(f"Parsed benchmark file: {benchmark_file.name}")
        print("=" * 60)

        for key, value in parsed["summary"].items():
            print(f"{key}: {value}")

        print("\nStaff preview:")
        print(parsed["staff"].head())

        print("\nCover preview:")
        print(parsed["cover"].head())


if __name__ == "__main__":
    main()