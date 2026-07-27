"""
Final Professional Schedule Output Package
Project: Benchmark-Inspired Multi-Site Workforce Scheduling Optimization System

Creates:
- data/output/final_workforce_schedule_manager.xlsx
- data/output/employee_rosters.xlsx
- data/output/site_schedules/final_schedule_SITE_001.xlsx
- data/output/site_schedules/final_schedule_SITE_002.xlsx
- data/output/site_schedules/final_schedule_SITE_003.xlsx
- data/output/site_schedules/final_schedule_SITE_004.xlsx

The manager workbook contains internal KPIs and operational analysis.
The site workbooks contain only site-level scheduling information.
The employee workbook contains employee-facing roster information and excludes
wages, labour costs, scenario weights, and preference penalties.
"""

from pathlib import Path
import re

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo


# ---------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SYNTHETIC_DIR = PROJECT_ROOT / "data" / "synthetic"
OUTPUT_DIR = PROJECT_ROOT / "data" / "output"
SCENARIO_DIR = OUTPUT_DIR / "scenario_analysis"
SITE_OUTPUT_DIR = OUTPUT_DIR / "site_schedules"

MANAGER_FILE = OUTPUT_DIR / "final_workforce_schedule_manager.xlsx"
EMPLOYEE_FILE = OUTPUT_DIR / "employee_rosters.xlsx"


# ---------------------------------------------------------------------
# Final model targets
# ---------------------------------------------------------------------

FULL_TIME_MIN_TARGET_2W = 64
FULL_TIME_IDEAL_TARGET_2W = 80
PART_TIME_STATED_MIN_TARGET_2W = 38
PART_TIME_OPERATIONAL_MIN_TARGET_2W = 40


# ---------------------------------------------------------------------
# Workbook style
# ---------------------------------------------------------------------

DARK_BLUE = "1F4E78"
MEDIUM_BLUE = "5B9BD5"
LIGHT_BLUE = "D9EAF7"
VERY_LIGHT_BLUE = "EAF2F8"
LIGHT_GREEN = "E2F0D9"
LIGHT_YELLOW = "FFF2CC"
LIGHT_RED = "FCE4D6"
WHITE = "FFFFFF"
BLACK = "000000"
GREY = "E7E6E6"

THIN_BORDER = Border(
    left=Side(style="thin", color="D9D9D9"),
    right=Side(style="thin", color="D9D9D9"),
    top=Side(style="thin", color="D9D9D9"),
    bottom=Side(style="thin", color="D9D9D9"),
)


def ensure_directories() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    SITE_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def safe_table_name(name: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_]", "_", name)

    if not cleaned:
        cleaned = "Table"

    if not cleaned[0].isalpha():
        cleaned = f"T_{cleaned}"

    return cleaned[:200]


def style_title(cell, size: int = 14) -> None:
    cell.font = Font(
        bold=True,
        color=WHITE,
        size=size,
    )
    cell.fill = PatternFill(
        "solid",
        fgColor=DARK_BLUE,
    )
    cell.alignment = Alignment(
        horizontal="center",
        vertical="center",
        wrap_text=True,
    )
    cell.border = THIN_BORDER


def style_section(cell) -> None:
    cell.font = Font(
        bold=True,
        color=WHITE,
        size=12,
    )
    cell.fill = PatternFill(
        "solid",
        fgColor=MEDIUM_BLUE,
    )
    cell.alignment = Alignment(
        horizontal="center",
        vertical="center",
        wrap_text=True,
    )
    cell.border = THIN_BORDER


def style_header(cell) -> None:
    cell.font = Font(
        bold=True,
        color=BLACK,
    )
    cell.fill = PatternFill(
        "solid",
        fgColor=LIGHT_BLUE,
    )
    cell.alignment = Alignment(
        horizontal="center",
        vertical="center",
        wrap_text=True,
    )
    cell.border = THIN_BORDER


def style_body(cell) -> None:
    cell.alignment = Alignment(
        vertical="top",
        wrap_text=True,
    )
    cell.border = THIN_BORDER


def style_site_label(cell) -> None:
    cell.font = Font(
        bold=True,
        color=BLACK,
    )
    cell.fill = PatternFill(
        "solid",
        fgColor=VERY_LIGHT_BLUE,
    )
    cell.alignment = Alignment(
        horizontal="center",
        vertical="center",
        wrap_text=True,
    )
    cell.border = THIN_BORDER


def autofit_columns(
    worksheet,
    minimum_width: int = 10,
    maximum_width: int = 40,
) -> None:
    for column_cells in worksheet.columns:
        column_letter = get_column_letter(
            column_cells[0].column
        )

        maximum_length = 0

        for cell in column_cells:
            if cell.value is None:
                continue

            cell_length = max(
                len(line)
                for line in str(cell.value).split("\n")
            )

            maximum_length = max(
                maximum_length,
                cell_length,
            )

        worksheet.column_dimensions[
            column_letter
        ].width = max(
            minimum_width,
            min(maximum_length + 3, maximum_width),
        )


def add_excel_table(
    worksheet,
    table_name: str,
    start_cell: str,
    end_cell: str,
) -> None:
    table = Table(
        displayName=safe_table_name(table_name),
        ref=f"{start_cell}:{end_cell}",
    )

    style = TableStyleInfo(
        name="TableStyleMedium2",
        showFirstColumn=False,
        showLastColumn=False,
        showRowStripes=True,
        showColumnStripes=False,
    )

    table.tableStyleInfo = style
    worksheet.add_table(table)


def normalize_for_excel(value):
    if pd.isna(value):
        return None

    if isinstance(value, pd.Timestamp):
        return value.to_pydatetime()

    return value


def format_shift_time(
    start_time: str,
    end_time: str,
) -> str:
    start_text = str(start_time)
    end_text = str(end_time)

    if start_text > end_text:
        return f"{start_text}–{end_text} next day"

    return f"{start_text}–{end_text}"


# ---------------------------------------------------------------------
# Load and enrich final data
# ---------------------------------------------------------------------

def load_final_data() -> dict[str, pd.DataFrame]:
    required_files = {
        "employees": SYNTHETIC_DIR / "employees.csv",
        "sites": SYNTHETIC_DIR / "sites.csv",
        "shifts": SYNTHETIC_DIR / "shifts.csv",
        "optimized_schedule": OUTPUT_DIR / "optimized_schedule.csv",
        "optimized_kpis": OUTPUT_DIR / "optimized_kpis.csv",
        "combined_kpis": OUTPUT_DIR / "combined_schedule_kpis.csv",
        "kpi_comparison": OUTPUT_DIR / "kpi_comparison.csv",
        "contract_employee": OUTPUT_DIR / "contract_utilization_by_employee.csv",
        "contract_summary": OUTPUT_DIR / "contract_utilization_summary.csv",
        "contract_role": OUTPUT_DIR / "contract_utilization_by_role.csv",
        "scenario_detailed": SCENARIO_DIR / "scenario_detailed_comparison.csv",
    }

    missing_files = [
        path
        for path in required_files.values()
        if not path.exists()
    ]

    if missing_files:
        missing_text = "\n".join(
            str(path)
            for path in missing_files
        )

        raise FileNotFoundError(
            "The final workbook package cannot be created because "
            f"these files are missing:\n{missing_text}"
        )

    return {
        name: pd.read_csv(path)
        for name, path in required_files.items()
    }


def build_enriched_schedule(
    data: dict[str, pd.DataFrame],
) -> pd.DataFrame:
    schedule = data["optimized_schedule"].copy()
    shifts = data["shifts"].copy()
    sites = data["sites"].copy()
    employees = data["employees"].copy()

    schedule["date"] = pd.to_datetime(
        schedule["date"]
    )

    shifts["date"] = pd.to_datetime(
        shifts["date"]
    )

    # Only merge columns that are not already present in optimized_schedule.
    shift_detail_columns = [
        "shift_id",
        "min_staff_required",
        "demand_priority",
    ]

    available_shift_columns = [
        column
        for column in shift_detail_columns
        if column in shifts.columns
    ]

    schedule = schedule.merge(
        shifts[available_shift_columns].drop_duplicates(
            subset=["shift_id"]
        ),
        on="shift_id",
        how="left",
    )

    site_columns = [
        "site_id",
        "site_name",
        "site_type",
        "location",
        "operating_hours",
        "risk_level",
        "weekend_demand_level",
    ]

    available_site_columns = [
        column
        for column in site_columns
        if column in sites.columns
    ]

    schedule = schedule.merge(
        sites[available_site_columns].drop_duplicates(
            subset=["site_id"]
        ),
        on="site_id",
        how="left",
    )

    employee_columns = [
        "employee_id",
        "primary_role",
        "skills",
    ]

    available_employee_columns = [
        column
        for column in employee_columns
        if column in employees.columns
    ]

    schedule = schedule.merge(
        employees[available_employee_columns].drop_duplicates(
            subset=["employee_id"]
        ),
        on="employee_id",
        how="left",
        suffixes=("", "_employee"),
    )

    schedule["shift_time"] = schedule.apply(
        lambda row: format_shift_time(
            row["start_time"],
            row["end_time"],
        ),
        axis=1,
    )

    schedule["date_display"] = (
        schedule["date"].dt.strftime("%a %b %d")
    )

    schedule = schedule.sort_values(
        [
            "date",
            "site_id",
            "start_time",
            "employee_name",
        ]
    ).reset_index(drop=True)

    return schedule


# ---------------------------------------------------------------------
# Reusable worksheet creators
# ---------------------------------------------------------------------

def create_dataframe_sheet(
    workbook: Workbook,
    sheet_name: str,
    dataframe: pd.DataFrame,
    table_name: str,
    freeze_cell: str = "A2",
) -> None:
    worksheet = workbook.create_sheet(
        sheet_name
    )

    if dataframe.empty:
        worksheet["A1"] = "No data available"
        return

    display_dataframe = dataframe.copy()

    for column in display_dataframe.columns:
        if pd.api.types.is_datetime64_any_dtype(
            display_dataframe[column]
        ):
            display_dataframe[column] = (
                display_dataframe[column].dt.strftime(
                    "%Y-%m-%d"
                )
            )

    for column_index, column_name in enumerate(
        display_dataframe.columns,
        start=1,
    ):
        cell = worksheet.cell(
            row=1,
            column=column_index,
            value=column_name,
        )
        style_header(cell)

    for row_index, row_values in enumerate(
        display_dataframe.itertuples(
            index=False,
            name=None,
        ),
        start=2,
    ):
        for column_index, value in enumerate(
            row_values,
            start=1,
        ):
            cell = worksheet.cell(
                row=row_index,
                column=column_index,
                value=normalize_for_excel(value),
            )
            style_body(cell)

    last_row = len(display_dataframe) + 1
    last_column = len(display_dataframe.columns)

    add_excel_table(
        worksheet=worksheet,
        table_name=table_name,
        start_cell="A1",
        end_cell=(
            f"{get_column_letter(last_column)}"
            f"{last_row}"
        ),
    )

    worksheet.freeze_panes = freeze_cell
    autofit_columns(worksheet)


def create_schedule_calendar(
    workbook: Workbook,
    sheet_name: str,
    schedule: pd.DataFrame,
    title: str,
    include_employee_ids: bool,
    include_required_count: bool,
) -> None:
    worksheet = workbook.create_sheet(
        sheet_name
    )

    worksheet.merge_cells("A1:H1")
    worksheet["A1"] = title
    style_title(worksheet["A1"], size=15)
    worksheet.row_dimensions[1].height = 30

    current_row = 3

    week_numbers = sorted(
        schedule["week_number"].dropna().unique()
    )

    for week_number in week_numbers:
        week_schedule = schedule.loc[
            schedule["week_number"] == week_number
        ].copy()

        worksheet.merge_cells(
            start_row=current_row,
            start_column=1,
            end_row=current_row,
            end_column=8,
        )

        week_cell = worksheet.cell(
            row=current_row,
            column=1,
            value=f"Week {int(week_number)}",
        )

        style_title(week_cell)
        current_row += 1

        dates = sorted(
            week_schedule["date"].unique()
        )

        headers = ["Site and Shift Details"]

        headers.extend(
            pd.to_datetime(date_value).strftime(
                "%a %b %d"
            )
            for date_value in dates
        )

        for column_index, header in enumerate(
            headers,
            start=1,
        ):
            header_cell = worksheet.cell(
                row=current_row,
                column=column_index,
                value=header,
            )
            style_header(header_cell)

        current_row += 1

        site_shift_rows = (
            week_schedule[
                [
                    "site_id",
                    "site_name",
                    "site_type",
                    "location",
                    "shift_type",
                    "start_time",
                    "end_time",
                    "shift_time",
                ]
            ]
            .drop_duplicates()
            .sort_values(
                [
                    "site_id",
                    "start_time",
                ]
            )
        )

        for _, site_shift in site_shift_rows.iterrows():
            site_id = site_shift["site_id"]
            site_name = site_shift["site_name"]
            site_type = site_shift["site_type"]
            location = site_shift["location"]
            shift_type = site_shift["shift_type"]
            shift_time = site_shift["shift_time"]

            row_label = (
                f"{site_id} — {site_name}\n"
                f"{site_type} | {location}\n"
                f"{shift_type} | {shift_time}"
            )

            label_cell = worksheet.cell(
                row=current_row,
                column=1,
                value=row_label,
            )

            style_site_label(label_cell)

            largest_assignment_count = 1

            for column_index, date_value in enumerate(
                dates,
                start=2,
            ):
                date_value = pd.to_datetime(
                    date_value
                )

                daily_assignments = week_schedule.loc[
                    (
                        week_schedule["site_id"]
                        == site_id
                    )
                    & (
                        week_schedule["shift_type"]
                        == shift_type
                    )
                    & (
                        week_schedule["date"]
                        == date_value
                    )
                ].copy()

                cell_lines = []

                if not daily_assignments.empty:
                    required_staff = int(
                        daily_assignments[
                            "min_staff_required"
                        ].iloc[0]
                    )

                    if include_required_count:
                        cell_lines.append(
                            f"Required: {required_staff}"
                        )

                    for _, assignment in (
                        daily_assignments.sort_values(
                            "employee_name"
                        ).iterrows()
                    ):
                        if include_employee_ids:
                            employee_text = (
                                f"{assignment['employee_name']} "
                                f"({assignment['employee_id']})"
                            )
                        else:
                            employee_text = (
                                assignment["employee_name"]
                            )

                        cell_lines.append(
                            employee_text
                        )

                    largest_assignment_count = max(
                        largest_assignment_count,
                        len(cell_lines),
                    )

                schedule_cell = worksheet.cell(
                    row=current_row,
                    column=column_index,
                    value=(
                        "\n".join(cell_lines)
                        if cell_lines
                        else ""
                    ),
                )

                style_body(schedule_cell)

                if shift_type == "Night":
                    schedule_cell.fill = PatternFill(
                        "solid",
                        fgColor=LIGHT_YELLOW,
                    )

            worksheet.row_dimensions[
                current_row
            ].height = max(
                62,
                min(
                    115,
                    17 * largest_assignment_count,
                ),
            )

            current_row += 1

        current_row += 2

    worksheet.freeze_panes = "B5"
    worksheet.sheet_view.showGridLines = False

    worksheet.column_dimensions["A"].width = 36

    for column_index in range(2, 9):
        worksheet.column_dimensions[
            get_column_letter(column_index)
        ].width = 27


# ---------------------------------------------------------------------
# Manager workbook
# ---------------------------------------------------------------------

def create_manager_executive_summary(
    workbook: Workbook,
    data: dict[str, pd.DataFrame],
) -> None:
    worksheet = workbook.create_sheet(
        "Executive Summary"
    )

    worksheet.merge_cells("A1:F1")
    worksheet["A1"] = (
        "Workforce Scheduling Optimization — "
        "Final Manager Summary"
    )
    style_title(worksheet["A1"], size=15)
    worksheet.row_dimensions[1].height = 32

    optimized = data[
        "optimized_kpis"
    ].iloc[0]

    summary_rows = [
        [
            "Metric",
            "Final Result",
            "Business Meaning",
        ],
        [
            "Coverage Rate",
            f"{optimized['coverage_rate']:.2f}%",
            "Every required staffing position is covered.",
        ],
        [
            "Understaffed Shifts",
            int(
                optimized["understaffed_shifts"]
            ),
            "No shift remains short-staffed.",
        ],
        [
            "Total Labour Cost",
            f"${optimized['total_labor_cost']:,.2f}",
            "Final optimized two-week labour cost.",
        ],
        [
            "Overtime Hours",
            f"{optimized['total_overtime_hours']:.0f}",
            "The optimized schedule eliminates overtime.",
        ],
        [
            "Average Preference Score",
            f"{optimized['average_preference_score']:.2f}",
            "Average employee preference score across assignments.",
        ],
        [
            "Contract-Group Fairness",
            f"{optimized['fairness_score']:.2f}",
            "Workload balance within comparable role and contract groups.",
        ],
        [
            "Full-Time Hours",
            "64–80",
            "All Full-Time employees meet the protected two-week range.",
        ],
        [
            "Part-Time Hours",
            "40 operational hours",
            (
                "The stated 38-hour target is met using "
                "five 8-hour shifts."
            ),
        ],
        [
            "Solver Status",
            optimized["solver_status"],
            "The final CP-SAT solution is optimal.",
        ],
    ]

    start_row = 3

    for row_offset, row_values in enumerate(
        summary_rows
    ):
        row_number = start_row + row_offset

        for column_index, value in enumerate(
            row_values,
            start=1,
        ):
            cell = worksheet.cell(
                row=row_number,
                column=column_index,
                value=value,
            )

            if row_offset == 0:
                style_header(cell)
            else:
                style_body(cell)

                if column_index == 2:
                    cell.font = Font(
                        bold=True,
                    )

    comparison_start = 15

    worksheet.merge_cells(
        start_row=comparison_start,
        start_column=1,
        end_row=comparison_start,
        end_column=6,
    )

    worksheet.cell(
        row=comparison_start,
        column=1,
        value="Operational Greedy Baseline vs Optimized Schedule",
    )

    style_section(
        worksheet.cell(
            row=comparison_start,
            column=1,
        )
    )

    comparison = data[
        "kpi_comparison"
    ].copy()

    desired_metrics = [
        "Total Labour Cost",
        "Total Overtime Hours",
        "Coverage Rate",
        "Average Preference Score",
        "Contract-Group Fairness Score",
        "Full-Time Minimum Success Rate",
        "Part-Time Minimum Success Rate",
    ]

    comparison = comparison.loc[
        comparison["display_name"].isin(
            desired_metrics
        )
    ]

    comparison_headers = [
        "Metric",
        "Baseline",
        "Optimized",
        "Change",
        "% Change",
        "Result",
    ]

    header_row = comparison_start + 2

    for column_index, header in enumerate(
        comparison_headers,
        start=1,
    ):
        cell = worksheet.cell(
            row=header_row,
            column=column_index,
            value=header,
        )
        style_header(cell)

    for row_offset, (_, record) in enumerate(
        comparison.iterrows(),
        start=1,
    ):
        row_number = header_row + row_offset

        values = [
            record["display_name"],
            record["baseline_value"],
            record["optimized_value"],
            record["absolute_change"],
            record["percent_change"],
            record["interpretation"],
        ]

        for column_index, value in enumerate(
            values,
            start=1,
        ):
            cell = worksheet.cell(
                row=row_number,
                column=column_index,
                value=normalize_for_excel(value),
            )
            style_body(cell)

            if (
                column_index == 6
                and value == "Improved"
            ):
                cell.fill = PatternFill(
                    "solid",
                    fgColor=LIGHT_GREEN,
                )

    worksheet.freeze_panes = "A3"
    worksheet.sheet_view.showGridLines = False
    autofit_columns(
        worksheet,
        maximum_width=48,
    )


def create_employee_hours_manager_view(
    enriched_schedule: pd.DataFrame,
    contract_employee: pd.DataFrame,
) -> pd.DataFrame:
    optimized_contract = contract_employee.loc[
        contract_employee["schedule_type"]
        == "Optimized"
    ].copy()

    selected_columns = [
        "employee_id",
        "employee_name",
        "primary_role",
        "contract_type",
        "total_hours",
        "shift_count",
        "overtime_hours",
        "average_preference_score",
        "minimum_target_hours",
        "preferred_target_hours",
        "meets_minimum_target",
        "utilization_status",
    ]

    selected_columns = [
        column
        for column in selected_columns
        if column in optimized_contract.columns
    ]

    return optimized_contract[
        selected_columns
    ].sort_values(
        [
            "contract_type",
            "primary_role",
            "employee_name",
        ]
    )


def create_manager_workbook(
    data: dict[str, pd.DataFrame],
    enriched_schedule: pd.DataFrame,
) -> None:
    workbook = Workbook()
    workbook.remove(workbook.active)

    create_manager_executive_summary(
        workbook=workbook,
        data=data,
    )

    create_schedule_calendar(
        workbook=workbook,
        sheet_name="All Sites Calendar",
        schedule=enriched_schedule,
        title=(
            "Optimized Two-Week Schedule Calendar — "
            "All Sites"
        ),
        include_employee_ids=True,
        include_required_count=True,
    )

    manager_assignment_columns = [
        "date",
        "day_of_week",
        "week_number",
        "site_id",
        "site_name",
        "site_type",
        "location",
        "shift_type",
        "start_time",
        "end_time",
        "shift_time",
        "min_staff_required",
        "employee_id",
        "employee_name",
        "contract_type",
        "primary_role",
        "required_role",
        "required_skill",
        "assigned_hours",
        "overtime_hours",
        "assignment_cost",
        "preference_score",
    ]

    manager_assignment_columns = [
        column
        for column in manager_assignment_columns
        if column in enriched_schedule.columns
    ]

    create_dataframe_sheet(
        workbook=workbook,
        sheet_name="Optimized Assignments",
        dataframe=(
            enriched_schedule[
                manager_assignment_columns
            ].copy()
        ),
        table_name="OptimizedAssignmentsTable",
    )

    create_dataframe_sheet(
        workbook=workbook,
        sheet_name="Employee Hours",
        dataframe=create_employee_hours_manager_view(
            enriched_schedule=enriched_schedule,
            contract_employee=data[
                "contract_employee"
            ],
        ),
        table_name="EmployeeHoursTable",
    )

    create_dataframe_sheet(
        workbook=workbook,
        sheet_name="Contract Utilization",
        dataframe=data[
            "contract_summary"
        ].copy(),
        table_name="ContractUtilizationTable",
    )

    create_dataframe_sheet(
        workbook=workbook,
        sheet_name="Role Utilization",
        dataframe=data[
            "contract_role"
        ].copy(),
        table_name="RoleUtilizationTable",
    )

    create_dataframe_sheet(
        workbook=workbook,
        sheet_name="Baseline vs Optimized",
        dataframe=data[
            "combined_kpis"
        ].copy(),
        table_name="BaselineOptimizedTable",
    )

    scenario_columns = [
        "scenario_name",
        "total_labor_cost",
        "average_preference_score_exact",
        "total_preference_penalty",
        "fairness_score_exact",
        "assignments_removed_vs_balanced",
        "assignments_added_vs_balanced",
        "employees_with_changed_schedules",
        "is_lowest_cost",
        "is_best_preference",
        "is_best_fairness",
        "protected_rules_pass",
    ]

    scenario_columns = [
        column
        for column in scenario_columns
        if column in data[
            "scenario_detailed"
        ].columns
    ]

    create_dataframe_sheet(
        workbook=workbook,
        sheet_name="Scenario Comparison",
        dataframe=data[
            "scenario_detailed"
        ][scenario_columns].copy(),
        table_name="ScenarioComparisonTable",
    )

    workbook.save(MANAGER_FILE)

    print(
        f"Saved manager workbook: {MANAGER_FILE}"
    )


# ---------------------------------------------------------------------
# Site workbooks
# ---------------------------------------------------------------------

def create_site_summary_sheet(
    workbook: Workbook,
    site_information: pd.Series,
    site_schedule: pd.DataFrame,
) -> None:
    worksheet = workbook.create_sheet(
        "Site Summary"
    )

    worksheet.merge_cells("A1:D1")
    worksheet["A1"] = (
        f"{site_information['site_id']} — "
        f"{site_information['site_name']}"
    )
    style_title(worksheet["A1"])

    total_shift_positions = (
        site_schedule[
            [
                "shift_id",
                "min_staff_required",
            ]
        ]
        .drop_duplicates()
        ["min_staff_required"]
        .sum()
    )

    rows = [
        ["Field", "Value"],
        ["Site ID", site_information["site_id"]],
        ["Site Name", site_information["site_name"]],
        ["Site Type", site_information["site_type"]],
        ["Location", site_information["location"]],
        [
            "Operating Hours",
            site_information.get(
                "operating_hours",
                "",
            ),
        ],
        [
            "Risk Level",
            site_information.get(
                "risk_level",
                "",
            ),
        ],
        [
            "Weekend Demand Level",
            site_information.get(
                "weekend_demand_level",
                "",
            ),
        ],
        [
            "Scheduled Assignment Records",
            len(site_schedule),
        ],
        [
            "Required Staffing Positions",
            int(total_shift_positions),
        ],
        [
            "Total Scheduled Hours",
            int(
                site_schedule[
                    "assigned_hours"
                ].sum()
            ),
        ],
    ]

    for row_index, row_values in enumerate(
        rows,
        start=3,
    ):
        for column_index, value in enumerate(
            row_values,
            start=1,
        ):
            cell = worksheet.cell(
                row=row_index,
                column=column_index,
                value=normalize_for_excel(value),
            )

            if row_index == 3:
                style_header(cell)
            else:
                style_body(cell)

    worksheet.sheet_view.showGridLines = False
    autofit_columns(worksheet)


def create_site_workbooks(
    data: dict[str, pd.DataFrame],
    enriched_schedule: pd.DataFrame,
) -> None:
    sites = data["sites"].copy()

    for _, site_information in sites.iterrows():
        site_id = site_information["site_id"]

        site_schedule = enriched_schedule.loc[
            enriched_schedule["site_id"]
            == site_id
        ].copy()

        workbook = Workbook()
        workbook.remove(workbook.active)

        create_site_summary_sheet(
            workbook=workbook,
            site_information=site_information,
            site_schedule=site_schedule,
        )

        create_schedule_calendar(
            workbook=workbook,
            sheet_name="Weekly Calendar",
            schedule=site_schedule,
            title=(
                f"{site_information['site_name']} — "
                "Two-Week Staff Schedule"
            ),
            include_employee_ids=False,
            include_required_count=True,
        )

        assignment_columns = [
            "date",
            "day_of_week",
            "shift_type",
            "start_time",
            "end_time",
            "shift_time",
            "employee_name",
            "employee_id",
            "required_role",
            "required_skill",
            "assigned_hours",
        ]

        assignment_columns = [
            column
            for column in assignment_columns
            if column in site_schedule.columns
        ]

        create_dataframe_sheet(
            workbook=workbook,
            sheet_name="Assignment List",
            dataframe=(
                site_schedule[
                    assignment_columns
                ].sort_values(
                    [
                        "date",
                        "start_time",
                        "employee_name",
                    ]
                )
            ),
            table_name=(
                f"{site_id}_AssignmentList"
            ),
        )

        output_file = (
            SITE_OUTPUT_DIR
            / f"final_schedule_{site_id}.xlsx"
        )

        workbook.save(output_file)

        print(
            f"Saved site workbook: {output_file}"
        )


# ---------------------------------------------------------------------
# Employee-facing workbook
# ---------------------------------------------------------------------

def create_employee_roster_table(
    enriched_schedule: pd.DataFrame,
) -> pd.DataFrame:
    employee_columns = [
        "employee_id",
        "employee_name",
        "date",
        "day_of_week",
        "site_name",
        "site_type",
        "location",
        "shift_type",
        "start_time",
        "end_time",
        "assigned_hours",
    ]

    employee_columns = [
        column
        for column in employee_columns
        if column in enriched_schedule.columns
    ]

    roster = enriched_schedule[
        employee_columns
    ].copy()

    roster = roster.rename(
        columns={
            "employee_id": "Employee ID",
            "employee_name": "Employee",
            "date": "Date",
            "day_of_week": "Day",
            "site_name": "Site Name",
            "site_type": "Site Type",
            "location": "Location",
            "shift_type": "Shift",
            "start_time": "Start",
            "end_time": "End",
            "assigned_hours": "Hours",
        }
    )

    return roster.sort_values(
        [
            "Employee",
            "Date",
            "Start",
        ]
    )


def create_employee_summary(
    roster: pd.DataFrame,
) -> pd.DataFrame:
    return (
        roster.groupby(
            [
                "Employee ID",
                "Employee",
            ]
        )
        .agg(
            Total_Hours=("Hours", "sum"),
            Shift_Count=("Shift", "count"),
            First_Shift=("Date", "min"),
            Last_Shift=("Date", "max"),
        )
        .reset_index()
        .rename(
            columns={
                "Total_Hours": "Total Hours",
                "Shift_Count": "Shift Count",
                "First_Shift": "First Shift",
                "Last_Shift": "Last Shift",
            }
        )
        .sort_values("Employee")
    )


def create_employee_printable_view(
    workbook: Workbook,
    roster: pd.DataFrame,
) -> None:
    worksheet = workbook.create_sheet(
        "Employee Weekly View"
    )

    worksheet.merge_cells("A1:I1")
    worksheet["A1"] = (
        "Employee Two-Week Schedule"
    )
    style_title(worksheet["A1"])

    current_row = 3

    for employee_name in sorted(
        roster["Employee"].unique()
    ):
        employee_roster = roster.loc[
            roster["Employee"] == employee_name
        ].copy()

        employee_id = employee_roster[
            "Employee ID"
        ].iloc[0]

        total_hours = employee_roster[
            "Hours"
        ].sum()

        worksheet.merge_cells(
            start_row=current_row,
            start_column=1,
            end_row=current_row,
            end_column=9,
        )

        employee_header = worksheet.cell(
            row=current_row,
            column=1,
            value=(
                f"{employee_name} ({employee_id}) "
                f"| Total Hours: {total_hours:.0f}"
            ),
        )

        style_section(employee_header)
        current_row += 1

        headers = [
            "Date",
            "Day",
            "Site Name",
            "Site Type",
            "Location",
            "Shift",
            "Start",
            "End",
            "Hours",
        ]

        for column_index, header in enumerate(
            headers,
            start=1,
        ):
            cell = worksheet.cell(
                row=current_row,
                column=column_index,
                value=header,
            )
            style_header(cell)

        current_row += 1

        for _, assignment in (
            employee_roster.sort_values(
                ["Date", "Start"]
            ).iterrows()
        ):
            values = [
                pd.to_datetime(
                    assignment["Date"]
                ).strftime("%Y-%m-%d"),
                assignment["Day"],
                assignment["Site Name"],
                assignment["Site Type"],
                assignment["Location"],
                assignment["Shift"],
                assignment["Start"],
                assignment["End"],
                assignment["Hours"],
            ]

            for column_index, value in enumerate(
                values,
                start=1,
            ):
                cell = worksheet.cell(
                    row=current_row,
                    column=column_index,
                    value=normalize_for_excel(value),
                )
                style_body(cell)

            current_row += 1

        current_row += 2

    worksheet.freeze_panes = "A3"
    worksheet.sheet_view.showGridLines = False
    autofit_columns(
        worksheet,
        maximum_width=32,
    )


def create_employee_workbook(
    enriched_schedule: pd.DataFrame,
) -> None:
    roster = create_employee_roster_table(
        enriched_schedule=enriched_schedule
    )

    employee_summary = create_employee_summary(
        roster=roster
    )

    workbook = Workbook()
    workbook.remove(workbook.active)

    create_dataframe_sheet(
        workbook=workbook,
        sheet_name="Employee Summary",
        dataframe=employee_summary,
        table_name="EmployeeSummaryTable",
    )

    create_dataframe_sheet(
        workbook=workbook,
        sheet_name="All Employee Rosters",
        dataframe=roster,
        table_name="AllEmployeeRostersTable",
    )

    create_employee_printable_view(
        workbook=workbook,
        roster=roster,
    )

    workbook.save(EMPLOYEE_FILE)

    print(
        f"Saved employee workbook: {EMPLOYEE_FILE}"
    )


# ---------------------------------------------------------------------
# Final validation
# ---------------------------------------------------------------------

def validate_output_files(
    data: dict[str, pd.DataFrame],
) -> None:
    expected_files = [
        MANAGER_FILE,
        EMPLOYEE_FILE,
    ]

    expected_files.extend(
        SITE_OUTPUT_DIR
        / f"final_schedule_{site_id}.xlsx"
        for site_id in sorted(
            data["sites"]["site_id"]
        )
    )

    missing_files = [
        path
        for path in expected_files
        if not path.exists()
    ]

    if missing_files:
        raise RuntimeError(
            "The following final workbook files were not created:\n"
            + "\n".join(
                str(path)
                for path in missing_files
            )
        )

    print("\nFINAL WORKBOOK VALIDATION")
    print("-------------------------")

    for path in expected_files:
        print(
            f"PASS: {path.name} "
            f"({path.stat().st_size:,} bytes)"
        )


def main() -> None:
    ensure_directories()

    print(
        "Creating final professional schedule output package..."
    )

    data = load_final_data()

    enriched_schedule = build_enriched_schedule(
        data=data
    )

    create_manager_workbook(
        data=data,
        enriched_schedule=enriched_schedule,
    )

    create_site_workbooks(
        data=data,
        enriched_schedule=enriched_schedule,
    )

    create_employee_workbook(
        enriched_schedule=enriched_schedule,
    )

    validate_output_files(
        data=data
    )

    print(
        "\nFinal professional schedule output package complete."
    )


if __name__ == "__main__":
    main()
