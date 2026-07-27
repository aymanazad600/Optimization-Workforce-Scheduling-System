from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter


# ---------------------------------------------------------
# Project paths
# ---------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]

INPUT_DIR = PROJECT_ROOT / "data" / "synthetic"
OUTPUT_DIR = PROJECT_ROOT / "data" / "output"

EMPLOYEES_FILE = INPUT_DIR / "employees.csv"
AVAILABILITY_FILE = INPUT_DIR / "availability.csv"
PREFERENCES_FILE = INPUT_DIR / "preferences.csv"
SITES_FILE = INPUT_DIR / "sites.csv"
SHIFTS_FILE = INPUT_DIR / "shifts.csv"

OPTIMIZED_SCHEDULE_FILE = OUTPUT_DIR / "optimized_schedule.csv"
CONTRACT_VALIDATION_FILE = (
    OUTPUT_DIR / "contract_utilization_by_employee.csv"
)
OPTIMIZED_KPIS_FILE = OUTPUT_DIR / "optimized_kpis.csv"

SUMMARY_WORKBOOK_FILE = (
    OUTPUT_DIR / "workforce_scheduling_project_summary.xlsx"
)


# ---------------------------------------------------------
# Final project description
# ---------------------------------------------------------

FINAL_PROJECT_MESSAGE = (
    "This project demonstrates an end-to-end multi-site workforce "
    "scheduling system. It transforms employee, site, availability, "
    "skill, certification, contract, and staffing-demand data into a "
    "validated two-week schedule using mathematical optimization. "
    "The system produces understandable operational outputs for "
    "managers, site supervisors, and employees."
)

# ---------------------------------------------------------
# File validation
# ---------------------------------------------------------

REQUIRED_FILES = {
    "Employees": EMPLOYEES_FILE,
    "Availability": AVAILABILITY_FILE,
    "Preferences": PREFERENCES_FILE,
    "Sites": SITES_FILE,
    "Shifts and Demand": SHIFTS_FILE,
    "Optimized Schedule": OPTIMIZED_SCHEDULE_FILE,
    "Contract Validation": CONTRACT_VALIDATION_FILE,
    "Optimized KPIs": OPTIMIZED_KPIS_FILE,
}


def validate_required_files() -> None:
    """Confirm that every required project CSV file exists."""

    missing_files = [
        f"{name}: {path}"
        for name, path in REQUIRED_FILES.items()
        if not path.exists()
    ]

    if missing_files:
        missing_text = "\n".join(missing_files)

        raise FileNotFoundError(
            "The summary workbook could not be created because "
            "the following files are missing:\n\n"
            f"{missing_text}"
        )


# ---------------------------------------------------------
# Data loading
# ---------------------------------------------------------

def load_project_data() -> dict[str, pd.DataFrame]:
    """Load the final input and output datasets used by the project."""

    validate_required_files()

    project_data = {
        "employees": pd.read_csv(EMPLOYEES_FILE),
        "availability": pd.read_csv(AVAILABILITY_FILE),
        "preferences": pd.read_csv(PREFERENCES_FILE),
        "sites": pd.read_csv(SITES_FILE),
        "shifts": pd.read_csv(SHIFTS_FILE),
        "schedule": pd.read_csv(OPTIMIZED_SCHEDULE_FILE),
        "contract_validation": pd.read_csv(
            CONTRACT_VALIDATION_FILE
        ),
        "kpis": pd.read_csv(OPTIMIZED_KPIS_FILE),
    }

    return project_data




# ---------------------------------------------------------
# Data preparation
# ---------------------------------------------------------

def make_friendly_column_name(column_name: str) -> str:
    """Convert a technical CSV column name into a readable Excel heading."""

    special_names = {
        "employee_id": "Employee ID",
        "employee_name": "Employee Name",
        "site_id": "Site ID",
        "site_name": "Site Name",
        "shift_id": "Shift ID",
        "schedule_type": "Schedule Type",
        "day_of_week": "Day",
        "shift_type": "Shift",
        "start_time": "Start",
        "end_time": "End",
        "week_number": "Week",
        "base_hourly_rate": "Base Hourly Rate",
        "overtime_hourly_rate": "Overtime Hourly Rate",
        "min_weekly_hours": "Minimum Weekly Hours",
        "max_weekly_hours": "Maximum Weekly Hours",
        "max_overtime_hours": "Maximum Overtime Hours",
        "preferred_site_id": "Preferred Site ID",
        "primary_role": "Primary Role",
        "contract_type": "Contract Type",
        "site_type": "Site Type",
        "required_role": "Role",
        "required_skill": "Required Skill",
        "assigned_hours": "Hours",
        "duration_hours": "Duration Hours",
        "min_staff_required": "Minimum Staff Required",
        "is_available": "Is Available",
        "availability_reason": "Availability Reason",
        "preference_score": "Preference Score",
        "preference_type": "Preference Type",
        "assignment_cost": "Assignment Cost",
        "overtime_hours": "Overtime Hours",
        "total_labor_cost": "Total Labour Cost",
        "average_preference_score": "Average Preference Score",
        "fairness_score": "Fairness Score",
        "solver_runtime_seconds": "Solver Runtime Seconds",
        "solver_status": "Solver Status",
        "coverage_rate": "Coverage Rate",
        "understaffed_shifts": "Understaffed Shifts",
        "total_required_staff": "Required Assignments",
        "total_assigned_staff": "Assigned Staff",
    }

    if column_name in special_names:
        return special_names[column_name]

    return column_name.replace("_", " ").title()


def rename_columns_friendly(
    dataframe: pd.DataFrame,
) -> pd.DataFrame:
    """Return a copy of a DataFrame with business-friendly headings."""

    renamed_dataframe = dataframe.copy()

    renamed_dataframe.columns = [
        make_friendly_column_name(column)
        for column in renamed_dataframe.columns
    ]

    return renamed_dataframe


def prepare_employees_sheet(
    employees: pd.DataFrame,
    sites: pd.DataFrame,
) -> pd.DataFrame:
    """Prepare employee details for the Employees Raw worksheet."""

    employee_data = employees.copy()

    preferred_sites = sites[
        ["site_id", "site_name"]
    ].rename(
        columns={
            "site_id": "preferred_site_id",
            "site_name": "preferred_site_name",
        }
    )

    employee_data = employee_data.merge(
        preferred_sites,
        on="preferred_site_id",
        how="left",
    )

    employee_columns = [
        "employee_id",
        "employee_name",
        "contract_type",
        "primary_role",
        "skills",
        "base_hourly_rate",
        "overtime_hourly_rate",
        "min_weekly_hours",
        "max_weekly_hours",
        "max_overtime_hours",
        "seniority_level",
        "preferred_site_id",
        "preferred_site_name",
    ]

    employee_data = employee_data[employee_columns]

    employee_data = employee_data.rename(
        columns={
            "employee_id": "Employee ID",
            "employee_name": "Employee Name",
            "contract_type": "Contract Type",
            "primary_role": "Primary Role",
            "skills": "Skills and Certifications",
            "base_hourly_rate": "Base Hourly Rate",
            "overtime_hourly_rate": "Overtime Hourly Rate",
            "min_weekly_hours": "Minimum Weekly Hours",
            "max_weekly_hours": "Maximum Weekly Hours",
            "max_overtime_hours": "Maximum Overtime Hours",
            "seniority_level": "Seniority Level",
            "preferred_site_id": "Preferred Site ID",
            "preferred_site_name": "Preferred Site",
        }
    )

    return employee_data


def prepare_generated_schedule(
    schedule: pd.DataFrame,
    sites: pd.DataFrame,
) -> pd.DataFrame:
    """Create the friendly Generated Schedule worksheet."""

    optimized_schedule = schedule.loc[
        schedule["schedule_type"].eq("Optimized")
    ].copy()

    site_details = sites[
        ["site_id", "site_name", "site_type", "location"]
    ].copy()

    optimized_schedule = optimized_schedule.merge(
        site_details,
        on="site_id",
        how="left",
        validate="many_to_one",
    )

    optimized_schedule["date"] = pd.to_datetime(
        optimized_schedule["date"],
        errors="raise",
    )

    optimized_schedule["week_number"] = (
        optimized_schedule["week_number"]
        .astype(str)
        .str.replace("Week ", "", regex=False)
    )

    generated_schedule = optimized_schedule[
        [
            "date",
            "day_of_week",
            "week_number",
            "site_name",
            "site_type",
            "location",
            "shift_type",
            "start_time",
            "end_time",
            "employee_id",
            "employee_name",
            "contract_type",
            "required_role",
            "required_skill",
            "assigned_hours",
        ]
    ].copy()

    generated_schedule = generated_schedule.rename(
        columns={
            "date": "Date",
            "day_of_week": "Day",
            "week_number": "Week",
            "site_name": "Site",
            "site_type": "Site Type",
            "location": "Location",
            "shift_type": "Shift",
            "start_time": "Start",
            "end_time": "End",
            "employee_id": "Employee ID",
            "employee_name": "Employee Name",
            "contract_type": "Contract Type",
            "required_role": "Role",
            "required_skill": "Required Skill",
            "assigned_hours": "Hours",
        }
    )

    generated_schedule["Week"] = (
        "Week " + generated_schedule["Week"]
    )

    generated_schedule = generated_schedule.sort_values(
        by=["Date", "Start", "Site", "Employee Name"],
        ascending=[True, True, True, True],
    ).reset_index(drop=True)

    return generated_schedule


def prepare_contract_validation(
    contract_validation: pd.DataFrame,
) -> pd.DataFrame:
    """Keep only optimized-schedule contract validation results."""

    optimized_validation = contract_validation.loc[
        contract_validation["schedule_type"].eq("Optimized")
    ].copy()

    optimized_validation = optimized_validation.sort_values(
        by=["contract_type", "employee_name"],
        ascending=[True, True],
    ).reset_index(drop=True)

    return rename_columns_friendly(optimized_validation)


def prepare_raw_sheets(
    project_data: dict[str, pd.DataFrame],
) -> dict[str, pd.DataFrame]:
    """Prepare all raw worksheets with readable headings."""

    return {
    "Project Overview": prepare_project_overview(
        project_data
    ),
    "How the System Works": prepare_how_system_works(),
    "Employees Raw": prepare_employees_sheet(
        project_data["employees"],
        project_data["sites"],
    ),
    "Availability Raw": rename_columns_friendly(
        project_data["availability"]
    ),
    "Preferences Raw": rename_columns_friendly(
        project_data["preferences"]
    ),
    "Sites Raw": rename_columns_friendly(
        project_data["sites"]
    ),
    "Shifts and Demand Raw": rename_columns_friendly(
        project_data["shifts"]
    ),
    "Generated Schedule": prepare_generated_schedule(
        project_data["schedule"],
        project_data["sites"],
    ),
    "Contract Validation": prepare_contract_validation(
        project_data["contract_validation"]
    ),
}


























# ---------------------------------------------------------
# Project Overview and system explanation
# ---------------------------------------------------------

def format_yes_no(value: object) -> str:
    """Convert Boolean-style values into business-friendly Yes or No."""

    if pd.isna(value):
        return ""

    if isinstance(value, bool):
        return "Yes" if value else "No"

    normalized_value = str(value).strip().lower()

    if normalized_value in {"true", "1", "yes", "pass"}:
        return "Yes"

    if normalized_value in {"false", "0", "no", "fail"}:
        return "No"

    return str(value)


def prepare_project_overview(
    project_data: dict[str, pd.DataFrame],
) -> pd.DataFrame:
    """Create the final Project Overview content."""

    employees = project_data["employees"]
    sites = project_data["sites"]
    shifts = project_data["shifts"]
    schedule = project_data["schedule"]
    kpis = project_data["kpis"].iloc[0]

    optimized_schedule = schedule.loc[
        schedule["schedule_type"].eq("Optimized")
    ].copy()

    planning_days = pd.to_datetime(
        shifts["date"],
        errors="raise",
    ).nunique()

    total_required_hours = (
        shifts["duration_hours"]
        * shifts["min_staff_required"]
    ).sum()

    overview_rows = [
        {
            "Section": "Project",
            "Metric": "Project Name",
            "Value": (
                "Optimization-Based Multi-Site "
                "Workforce Scheduling System"
            ),
        },
        {
            "Section": "Project",
            "Metric": "Project Description",
            "Value": FINAL_PROJECT_MESSAGE,
        },
        {
            "Section": "System Scale",
            "Metric": "Employees",
            "Value": len(employees),
        },
        {
            "Section": "System Scale",
            "Metric": "Sites",
            "Value": len(sites),
        },
        {
            "Section": "System Scale",
            "Metric": "Planning Days",
            "Value": planning_days,
        },
        {
            "Section": "System Scale",
            "Metric": "Shift and Demand Rows",
            "Value": len(shifts),
        },
        {
            "Section": "System Scale",
            "Metric": "Required Assignments",
            "Value": int(kpis["total_required_staff"]),
        },
        {
            "Section": "System Scale",
            "Metric": "Required Hours",
            "Value": float(total_required_hours),
        },
        {
            "Section": "Final Results",
            "Metric": "Generated Assignments",
            "Value": len(optimized_schedule),
        },
        {
            "Section": "Final Results",
            "Metric": "Scheduled Hours",
            "Value": float(
                optimized_schedule["assigned_hours"].sum()
            ),
        },
        {
            "Section": "Final Results",
            "Metric": "Coverage Rate",
            "Value": float(kpis["coverage_rate"]),
        },
        {
            "Section": "Final Results",
            "Metric": "Understaffed Shifts",
            "Value": int(kpis["understaffed_shifts"]),
        },
        {
            "Section": "Final Results",
            "Metric": "Overtime Hours",
            "Value": float(kpis["total_overtime_hours"]),
        },
        {
            "Section": "Final Results",
            "Metric": "Full-Time Minimum Compliance",
            "Value": format_yes_no(kpis["full_time_min_pass"]),
        },
        {
            "Section": "Final Results",
            "Metric": "Part-Time Minimum Compliance",
            "Value": format_yes_no(kpis["part_time_min_pass"]),
        },
        {
            "Section": "Final Results",
            "Metric": "Full-Time Hours Range",
            "Value": (
                f"{kpis['full_time_min_hours']:.0f}"
                f"–{kpis['full_time_max_hours']:.0f}"
            ),
        },
        {
            "Section": "Final Results",
            "Metric": "Part-Time Hours Range",
            "Value": (
                f"{kpis['part_time_min_hours']:.0f}"
                f"–{kpis['part_time_max_hours']:.0f}"
            ),
        },
        {
            "Section": "Final Results",
            "Metric": "Total Labour Cost",
            "Value": float(kpis["total_labor_cost"]),
        },
        {
            "Section": "Final Results",
            "Metric": "Average Preference Score",
            "Value": float(
                kpis["average_preference_score"]
            ),
        },
        {
            "Section": "Final Results",
            "Metric": "Fairness Score",
            "Value": float(kpis["fairness_score"]),
        },
        {
            "Section": "Optimization",
            "Metric": "Optimization Method",
            "Value": kpis["optimization_method"],
        },
        {
            "Section": "Optimization",
            "Metric": "Solver Status",
            "Value": kpis["solver_status"],
        },
        {
            "Section": "Optimization",
            "Metric": "Solver Runtime",
            "Value": (
                f"{kpis['solver_runtime_seconds']:.2f} seconds"
            ),
        },
        {
            "Section": "Validation",
            "Metric": "Coverage Validation",
            "Value": format_yes_no(kpis["coverage_pass"]),
        },
        {
            "Section": "Validation",
            "Metric": "Duplicate Employee-Day Assignments",
            "Value": int(
                kpis["duplicate_employee_day_count"]
            ),
        },
        {
            "Section": "Validation",
            "Metric": "Full-Time Maximum Compliance",
            "Value": format_yes_no(kpis["full_time_max_pass"]),
        },
    ]

    return pd.DataFrame(overview_rows)


def prepare_how_system_works() -> pd.DataFrame:
    """Explain only the operation of the final scheduling product."""

    system_steps = [
        {
            "Step": 1,
            "Stage": "Input Data",
            "Explanation": (
                "The system reads employee, contract, role, skill, "
                "certification, wage, preferred-site, availability, "
                "shift-preference, site, and staffing-demand data."
            ),
        },
        {
            "Step": 2,
            "Stage": "Eligibility Checking",
            "Explanation": (
                "Each employee-shift combination is checked for "
                "availability, required role, required skill or "
                "certification, and other assignment requirements. "
                "Only eligible combinations become optimization "
                "decision variables."
            ),
        },
        {
            "Step": 3,
            "Stage": "Contract Rules",
            "Explanation": (
                "The schedule enforces coverage, one assignment per "
                "employee per day, weekly limits, overtime limits, "
                "and final minimum and preferred hour targets for "
                "full-time and part-time employees."
            ),
        },
        {
            "Step": 4,
            "Stage": "Four-Stage Lexicographic Optimization",
            "Explanation": (
                "The solver optimizes objectives in strict priority "
                "order. It first maximizes feasible full-time hours, "
                "then minimizes overtime, then improves employee "
                "preference satisfaction, and finally improves "
                "workload fairness without weakening higher-priority "
                "results."
            ),
        },
        {
            "Step": 5,
            "Stage": "Validation",
            "Explanation": (
                "The completed schedule is checked for complete "
                "coverage, understaffing, duplicate daily "
                "assignments, contract-hour compliance, overtime, "
                "employee utilization, preference quality, labour "
                "cost, and workload fairness."
            ),
        },
        {
            "Step": 6,
            "Stage": "Generated Outputs",
            "Explanation": (
                "The system produces the optimized schedule, manager "
                "workbook, employee rosters, individual site "
                "schedules, contract-validation results, KPI files, "
                "Power BI reporting data, and this consolidated "
                "project-summary workbook."
            ),
        },
    ]

    return pd.DataFrame(system_steps)



# ---------------------------------------------------------
# Excel workbook formatting
# ---------------------------------------------------------

HEADER_FILL = PatternFill(
    fill_type="solid",
    fgColor="1F4E78",
)

SECTION_FILL = PatternFill(
    fill_type="solid",
    fgColor="D9EAF7",
)

TITLE_FILL = PatternFill(
    fill_type="solid",
    fgColor="17365D",
)

HEADER_FONT = Font(
    color="FFFFFF",
    bold=True,
)

TITLE_FONT = Font(
    color="FFFFFF",
    bold=True,
    size=16,
)

SECTION_FONT = Font(
    bold=True,
    color="17365D",
)

THIN_GRAY_BORDER = Border(
    left=Side(style="thin", color="D9D9D9"),
    right=Side(style="thin", color="D9D9D9"),
    top=Side(style="thin", color="D9D9D9"),
    bottom=Side(style="thin", color="D9D9D9"),
)


def calculate_column_width(
    worksheet,
    column_number: int,
    maximum_width: int = 45,
) -> int:
    """Calculate a readable width for one Excel column."""

    longest_value = 0

    for cell in worksheet.iter_cols(
        min_col=column_number,
        max_col=column_number,
    ):
        for current_cell in cell:
            if current_cell.value is None:
                continue

            cell_length = len(str(current_cell.value))

            if cell_length > longest_value:
                longest_value = cell_length

    return min(longest_value + 2, maximum_width)


def apply_standard_worksheet_formatting(
    worksheet,
    freeze_cell: str = "A2",
) -> None:
    """Apply common formatting to a data worksheet."""

    worksheet.freeze_panes = freeze_cell
    worksheet.auto_filter.ref = worksheet.dimensions

    for cell in worksheet[1]:
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(
            horizontal="center",
            vertical="center",
            wrap_text=True,
        )
        cell.border = THIN_GRAY_BORDER

    worksheet.row_dimensions[1].height = 30

    for row in worksheet.iter_rows(
        min_row=2,
        max_row=worksheet.max_row,
        min_col=1,
        max_col=worksheet.max_column,
    ):
        for cell in row:
            cell.alignment = Alignment(
                vertical="top",
                wrap_text=False,
            )
            cell.border = THIN_GRAY_BORDER

    for column_number in range(
        1,
        worksheet.max_column + 1,
    ):
        column_letter = get_column_letter(column_number)

        worksheet.column_dimensions[
            column_letter
        ].width = calculate_column_width(
            worksheet,
            column_number,
        )


def apply_currency_formats(worksheet) -> None:
    """Apply currency formatting to wage and cost columns."""

    currency_headings = {
        "Base Hourly Rate",
        "Overtime Hourly Rate",
        "Assignment Cost",
        "Total Labour Cost",
    }

    for column_number, cell in enumerate(
        worksheet[1],
        start=1,
    ):
        if cell.value in currency_headings:
            for row_number in range(
                2,
                worksheet.max_row + 1,
            ):
                worksheet.cell(
                    row=row_number,
                    column=column_number,
                ).number_format = '$#,##0.00'


def apply_date_and_time_formats(worksheet) -> None:
    """Apply date and military-time formatting."""

    for column_number, cell in enumerate(
        worksheet[1],
        start=1,
    ):
        if cell.value == "Date":
            for row_number in range(
                2,
                worksheet.max_row + 1,
            ):
                worksheet.cell(
                    row=row_number,
                    column=column_number,
                ).number_format = "mmm-dd-yy"

        if cell.value in {"Start", "End"}:
            for row_number in range(
                2,
                worksheet.max_row + 1,
            ):
                current_cell = worksheet.cell(
                    row=row_number,
                    column=column_number,
                )

                current_cell.number_format = "hh:mm"


def apply_numeric_formats(worksheet) -> None:
    """Apply readable whole-number and decimal formatting."""

    whole_number_headings = {
        "Hours",
        "Duration Hours",
        "Minimum Staff Required",
        "Minimum Weekly Hours",
        "Maximum Weekly Hours",
        "Maximum Overtime Hours",
        "Total Hours",
        "Shift Count",
        "Overtime Hours",
        "Minimum Target Hours",
        "Preferred Target Hours",
        "Hours Above Or Below Minimum",
    }

    decimal_headings = {
        "Preference Score",
        "Average Preference Score",
    }

    for column_number, cell in enumerate(
        worksheet[1],
        start=1,
    ):
        if cell.value in whole_number_headings:
            for row_number in range(
                2,
                worksheet.max_row + 1,
            ):
                worksheet.cell(
                    row=row_number,
                    column=column_number,
                ).number_format = "0.00"

        if cell.value in decimal_headings:
            for row_number in range(
                2,
                worksheet.max_row + 1,
            ):
                worksheet.cell(
                    row=row_number,
                    column=column_number,
                ).number_format = "0.00"


def format_project_overview_sheet(worksheet) -> None:
    """Format the Project Overview as a management summary."""

    worksheet.freeze_panes = "A2"

    for cell in worksheet[1]:
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(
            horizontal="center",
            vertical="center",
        )
        cell.border = THIN_GRAY_BORDER

    previous_section = None

    for row_number in range(
        2,
        worksheet.max_row + 1,
    ):
        section_cell = worksheet.cell(
            row=row_number,
            column=1,
        )
        metric_cell = worksheet.cell(
            row=row_number,
            column=2,
        )
        value_cell = worksheet.cell(
            row=row_number,
            column=3,
        )

        current_section = section_cell.value

        if current_section != previous_section:
            section_cell.fill = SECTION_FILL
            section_cell.font = SECTION_FONT
            metric_cell.fill = SECTION_FILL
            value_cell.fill = SECTION_FILL

        metric_cell.font = Font(bold=True)

        for cell in (
            section_cell,
            metric_cell,
            value_cell,
        ):
            cell.border = THIN_GRAY_BORDER
            cell.alignment = Alignment(
                vertical="top",
                wrap_text=True,
            )

        if metric_cell.value == "Coverage Rate":
            value_cell.number_format = '0.00"%"'

        if metric_cell.value == "Total Labour Cost":
            value_cell.number_format = '$#,##0.00'

        if metric_cell.value in {
            "Required Hours",
            "Scheduled Hours",
            "Overtime Hours",
            "Average Preference Score",
            "Fairness Score",
        }:
            value_cell.number_format = "0.00"

        previous_section = current_section

    worksheet.column_dimensions["A"].width = 18
    worksheet.column_dimensions["B"].width = 34
    worksheet.column_dimensions["C"].width = 95

    worksheet.auto_filter.ref = worksheet.dimensions
    worksheet.row_dimensions[1].height = 28


def format_how_system_works_sheet(worksheet) -> None:
    """Format the six-stage final-product explanation."""

    apply_standard_worksheet_formatting(
        worksheet,
        freeze_cell="A2",
    )

    worksheet.column_dimensions["A"].width = 10
    worksheet.column_dimensions["B"].width = 38
    worksheet.column_dimensions["C"].width = 100

    for row_number in range(
        2,
        worksheet.max_row + 1,
    ):
        worksheet.row_dimensions[row_number].height = 70

        worksheet.cell(
            row=row_number,
            column=1,
        ).alignment = Alignment(
            horizontal="center",
            vertical="top",
        )

        worksheet.cell(
            row=row_number,
            column=2,
        ).font = Font(bold=True)

        worksheet.cell(
            row=row_number,
            column=3,
        ).alignment = Alignment(
            vertical="top",
            wrap_text=True,
        )


def format_generated_schedule_sheet(worksheet) -> None:
    """Apply manager-friendly formatting to Generated Schedule."""

    apply_standard_worksheet_formatting(
        worksheet,
        freeze_cell="A2",
    )

    apply_date_and_time_formats(worksheet)
    apply_numeric_formats(worksheet)

    preferred_widths = {
        "A": 14,
        "B": 12,
        "C": 12,
        "D": 30,
        "E": 24,
        "F": 24,
        "G": 14,
        "H": 10,
        "I": 10,
        "J": 14,
        "K": 24,
        "L": 16,
        "M": 22,
        "N": 28,
        "O": 10,
    }

    for column_letter, width in preferred_widths.items():
        worksheet.column_dimensions[
            column_letter
        ].width = width


def format_workbook(
    workbook,
) -> None:
    """Apply final formatting to every worksheet."""

    for worksheet in workbook.worksheets:
        if worksheet.title == "Project Overview":
            format_project_overview_sheet(worksheet)

        elif worksheet.title == "How the System Works":
            format_how_system_works_sheet(worksheet)

        elif worksheet.title == "Generated Schedule":
            format_generated_schedule_sheet(worksheet)

        else:
            apply_standard_worksheet_formatting(
                worksheet,
                freeze_cell="A2",
            )

            apply_currency_formats(worksheet)
            apply_date_and_time_formats(worksheet)
            apply_numeric_formats(worksheet)

    workbook.active = 0


# ---------------------------------------------------------
# Workbook creation
# ---------------------------------------------------------

def create_summary_workbook() -> Path:
    """Create the final consolidated project summary workbook."""

    project_data = load_project_data()
    prepared_sheets = prepare_raw_sheets(project_data)

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    with pd.ExcelWriter(
        SUMMARY_WORKBOOK_FILE,
        engine="openpyxl",
    ) as excel_writer:
        for sheet_name, dataframe in prepared_sheets.items():
            dataframe.to_excel(
                excel_writer,
                sheet_name=sheet_name,
                index=False,
            )

        workbook = excel_writer.book
        format_workbook(workbook)

    return SUMMARY_WORKBOOK_FILE



if __name__ == "__main__":
    workbook_path = create_summary_workbook()

    print("\n" + "=" * 60)
    print("FINAL SUMMARY WORKBOOK CREATED")
    print("=" * 60)
    print(f"Output: {workbook_path}")
    print("Worksheets: 9")
    print("=" * 60)