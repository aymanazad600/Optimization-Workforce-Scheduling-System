from pathlib import Path
import pandas as pd


def time_to_minutes(time_str):
    """
    Convert HH:MM time string to minutes after midnight.

    Example:
    06:00 -> 360
    14:00 -> 840
    22:00 -> 1320
    """
    hour, minute = time_str.split(":")
    return int(hour) * 60 + int(minute)


def classify_shift(row):
    """
    Convert a 15-minute interval into one of three project shifts.

    Project shift design:
    - Morning: 06:00 to 14:00
    - Evening: 14:00 to 22:00
    - Night:   22:00 to 06:00

    Important:
    The benchmark horizon starts at 06:00 on day 1 and ends at 06:00 on day 8.
    So intervals from 00:00 to 06:00 belong to the previous night's shift.

    Example:
    Day 2, 01:00 belongs to Day 1 Night.
    Day 8, 02:00 belongs to Day 7 Night.
    """
    start_minutes = time_to_minutes(row["interval_start"])
    calendar_day = int(row["day"])

    # Morning shift: same calendar day
    if 6 * 60 <= start_minutes < 14 * 60:
        return pd.Series(
            {
                "schedule_day": calendar_day,
                "shift_name": "Morning",
                "shift_start": "06:00",
                "shift_end": "14:00",
            }
        )

    # Evening shift: same calendar day
    if 14 * 60 <= start_minutes < 22 * 60:
        return pd.Series(
            {
                "schedule_day": calendar_day,
                "shift_name": "Evening",
                "shift_start": "14:00",
                "shift_end": "22:00",
            }
        )

    # Night shift, first part: 22:00 to 00:00, same schedule day
    if 22 * 60 <= start_minutes < 24 * 60:
        return pd.Series(
            {
                "schedule_day": calendar_day,
                "shift_name": "Night",
                "shift_start": "22:00",
                "shift_end": "06:00",
            }
        )

    # Night shift, second part: 00:00 to 06:00, previous schedule day
    if 0 <= start_minutes < 6 * 60:
        return pd.Series(
            {
                "schedule_day": calendar_day - 1,
                "shift_name": "Night",
                "shift_start": "22:00",
                "shift_end": "06:00",
            }
        )

    raise ValueError(f"Could not classify interval start time: {row['interval_start']}")


def convert_cover_to_shift_demand(cover_df, horizon_days):
    """
    Convert 15-minute benchmark cover requirements into shift-level demand.

    For each schedule day, shift, and task, we calculate:
    - total demand hours
    - average staff requirement
    - peak staff requirement
    - required staff for our simplified model

    For the project model, we use peak_staff_required because assigning
    fewer than the peak could cause undercoverage during some intervals.
    """
    cover_df = cover_df.copy()

    shift_info = cover_df.apply(classify_shift, axis=1)
    cover_df = pd.concat([cover_df, shift_info], axis=1)

    # Keep only schedule days inside the 7-day horizon
    cover_df = cover_df[
        (cover_df["schedule_day"] >= 1)
        & (cover_df["schedule_day"] <= horizon_days)
    ].copy()

    grouped = (
        cover_df
        .groupby(
            [
                "schedule_day",
                "shift_name",
                "shift_start",
                "shift_end",
                "task_id",
            ],
            as_index=False,
        )
        .agg(
            interval_count=("min_cover", "count"),
            total_min_cover_intervals=("min_cover", "sum"),
            total_max_cover_intervals=("max_cover", "sum"),
            peak_min_cover=("min_cover", "max"),
            peak_max_cover=("max_cover", "max"),
        )
    )

    # Each interval is 15 minutes = 0.25 hours
    grouped["demand_hours"] = grouped["total_min_cover_intervals"] * 0.25

    grouped["average_staff_required"] = (
        grouped["total_min_cover_intervals"] / grouped["interval_count"]
    )

    grouped["peak_staff_required"] = grouped["peak_min_cover"]

    # This is the simplified demand value we will use in our current solver
    grouped["required_staff"] = grouped["peak_staff_required"]

    # Sort for readability
    shift_order = {"Morning": 1, "Evening": 2, "Night": 3}
    grouped["shift_order"] = grouped["shift_name"].map(shift_order)

    grouped = grouped.sort_values(
        by=["schedule_day", "shift_order", "task_id"]
    ).drop(columns=["shift_order"])

    return grouped


def convert_instance(instance_name, processed_folder):
    """
    Convert one parsed benchmark cover CSV into project-level shift demand.
    """
    processed_folder = Path(processed_folder)

    cover_path = processed_folder / f"{instance_name}_cover.csv"
    summary_path = processed_folder / f"{instance_name}_summary.csv"

    if not cover_path.exists():
        raise FileNotFoundError(f"Cover file not found: {cover_path}")

    if not summary_path.exists():
        raise FileNotFoundError(f"Summary file not found: {summary_path}")

    cover_df = pd.read_csv(cover_path)
    summary_df = pd.read_csv(summary_path)

    horizon_days = int(summary_df.loc[0, "horizon_days"])
    num_tasks = int(summary_df.loc[0, "num_tasks"])

    shift_demand_df = convert_cover_to_shift_demand(
        cover_df=cover_df,
        horizon_days=horizon_days,
    )

    expected_shift_rows = horizon_days * 3 * num_tasks
    actual_shift_rows = len(shift_demand_df)

    output_path = processed_folder / f"{instance_name}_shift_demand.csv"
    shift_demand_df.to_csv(output_path, index=False)

    conversion_summary = {
        "instance_name": instance_name,
        "horizon_days": horizon_days,
        "num_tasks": num_tasks,
        "expected_shift_rows": expected_shift_rows,
        "actual_shift_rows": actual_shift_rows,
        "shift_rows_match_expected": expected_shift_rows == actual_shift_rows,
        "total_demand_hours_from_shift_table": shift_demand_df["demand_hours"].sum(),
        "total_required_staff_assignments": shift_demand_df["required_staff"].sum(),
    }

    return shift_demand_df, conversion_summary


def main():
    processed_folder = Path("data/benchmarks/processed")

    instances = [
        "5_7_10_2",
        "15_7_30_4",
    ]

    all_summaries = []

    for instance_name in instances:
        shift_demand_df, conversion_summary = convert_instance(
            instance_name=instance_name,
            processed_folder=processed_folder,
        )

        all_summaries.append(conversion_summary)

        print("\n" + "=" * 60)
        print(f"Converted benchmark instance: {instance_name}")
        print("=" * 60)

        for key, value in conversion_summary.items():
            print(f"{key}: {value}")

        print("\nShift demand preview:")
        print(shift_demand_df.head(12))

    summary_output = processed_folder / "benchmark_shift_conversion_summary.csv"
    pd.DataFrame(all_summaries).to_csv(summary_output, index=False)

    print("\n" + "=" * 60)
    print("Shift conversion complete.")
    print(f"Summary saved to: {summary_output}")
    print("=" * 60)


if __name__ == "__main__":
    main()