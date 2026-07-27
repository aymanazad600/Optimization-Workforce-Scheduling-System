"""
Final Schedule Excel Workbook
Project: Benchmark-Inspired Multi-Site Workforce Scheduling Optimization System

This script creates a business-readable Excel workbook from the optimized schedule.

Outputs:
- data/output/final_workforce_schedule.xlsx

Workbook sheets:
1. Executive Summary
2. Weekly Calendar
3. Optimized Schedule
4. Employee Hours
5. Contract Utilization
6. Scenario Summary
"""

from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Border, Side, Alignment
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo


PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = PROJECT_ROOT / "data" / "output"
SCENARIO_OUTPUT_DIR = OUTPUT_DIR / "scenario_analysis"

OUTPUT_FILE = OUTPUT_DIR / "final_workforce_schedule.xlsx"


# -----------------------------
# Styling
# -----------------------------

TITLE_FILL = "1F4E78"
HEADER_FILL = "D9EAF7"
SUBHEADER_FILL = "EAF2F8"
LIGHT_GREEN_FILL = "E2F0D9"
LIGHT_RED_FILL = "FCE4D6"
LIGHT_YELLOW_FILL = "FFF2CC"

WHITE_FONT = "FFFFFF"
BLACK_FONT = "000000"

THIN_BORDER = Border(
    left=Side(style="thin", color="D9D9D9"),
    right=Side(style="thin", color="D9D9D9"),
    top=Side(style="thin", color="D9D9D9"),
    bottom=Side(style="thin", color="D9D9D9"),
)


def style_title_cell(cell) -> None:
    """Apply title style to a cell."""
    cell.font = Font(bold=True, color=WHITE_FONT, size=14)
    cell.fill = PatternFill("solid", fgColor=TITLE_FILL)
    cell.alignment = Alignment(horizontal="center", vertical="center")


def style_header_cell(cell) -> None:
    """Apply header style to a cell."""
    cell.font = Font(bold=True, color=BLACK_FONT)
    cell.fill = PatternFill("solid", fgColor=HEADER_FILL)
    cell.border = THIN_BORDER
    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)


def style_body_cell(cell) -> None:
    """Apply body style to a cell."""
    cell.border = THIN_BORDER
    cell.alignment = Alignment(vertical="top", wrap_text=True)


def autofit_columns(ws, max_width: int = 45) -> None:
    """Auto-adjust column widths with a maximum cap."""

    for column_cells in ws.columns:
        column_letter = get_column_letter(column_cells[0].column)
        max_length = 0

        for cell in column_cells:
            if cell.value is not None:
                max_length = max(max_length, len(str(cell.value)))

        adjusted_width = min(max_length + 3, max_width)
        ws.column_dimensions[column_letter].width = max(adjusted_width, 12)


def add_table(ws, table_name: str, start_cell: str, end_cell: str) -> None:
    """Add Excel table formatting to a range."""

    table = Table(displayName=table_name, ref=f"{start_cell}:{end_cell}")

    style = TableStyleInfo(
        name="TableStyleMedium2",
        showFirstColumn=False,
        showLastColumn=False,
        showRowStripes=True,
        showColumnStripes=False,
    )

    table.tableStyleInfo = style
    ws.add_table(table)


# -----------------------------
# Load data
# -----------------------------

def load_data() -> dict[str, pd.DataFrame]:
    """Load required output files."""

    data = {
        "optimized_schedule": pd.read_csv(OUTPUT_DIR / "optimized_schedule.csv"),
        "optimized_kpis": pd.read_csv(OUTPUT_DIR / "optimized_kpis.csv"),
        "baseline_kpis": pd.read_csv(OUTPUT_DIR / "baseline_kpis.csv"),
        "kpi_comparison": pd.read_csv(OUTPUT_DIR / "kpi_comparison.csv"),
        "workload_summary": pd.read_csv(OUTPUT_DIR / "workload_summary.csv"),
        "contract_summary": pd.read_csv(OUTPUT_DIR / "contract_utilization_summary.csv"),
        "scenario_summary": pd.read_csv(SCENARIO_OUTPUT_DIR / "scenario_summary.csv"),
    }

    return data


# -----------------------------
# Workbook sheets
# -----------------------------

def create_executive_summary_sheet(wb: Workbook, data: dict[str, pd.DataFrame]) -> None:
    """Create executive summary sheet."""

    ws = wb.create_sheet("Executive Summary")

    ws.merge_cells("A1:F1")
    ws["A1"] = "Workforce Scheduling Optimization — Executive Summary"
    style_title_cell(ws["A1"])
    ws.row_dimensions[1].height = 28

    optimized = data["optimized_kpis"].iloc[0]
    comparison = data["kpi_comparison"]

    summary_rows = [
        ["Metric", "Final Optimized Result", "Business Meaning"],
        ["Coverage Rate", f"{optimized['coverage_rate']:.2f}%", "All required staffing demand is covered."],
        ["Understaffed Shifts", int(optimized["understaffed_shifts"]), "No shift is left short-staffed."],
        ["Total Labour Cost", f"${optimized['total_labor_cost']:,.2f}", "Total wage cost of the optimized schedule."],
        ["Overtime Hours", f"{optimized['total_overtime_hours']:.0f}", "Overtime was eliminated in the optimized schedule."],
        ["Average Preference Score", f"{optimized['average_preference_score']:.2f}", "Employee shift preference satisfaction."],
        ["Fairness Score", f"{optimized['fairness_score']:.2f}", "Workload balance score."],
        ["Solver Status", optimized["solver_status"], "The optimization solver found a valid optimal solution."],
    ]

    for row_index, row_values in enumerate(summary_rows, start=3):
        for col_index, value in enumerate(row_values, start=1):
            cell = ws.cell(row=row_index, column=col_index, value=value)

            if row_index == 3:
                style_header_cell(cell)
            else:
                style_body_cell(cell)

    ws.merge_cells("A13:F13")
    ws["A13"] = "Baseline vs Optimized Improvement"
    style_title_cell(ws["A13"])

    improvement_headers = [
        "Metric",
        "Baseline",
        "Optimized",
        "Change",
        "Percent Change",
        "Interpretation",
    ]

    for col_index, header in enumerate(improvement_headers, start=1):
        cell = ws.cell(row=15, column=col_index, value=header)
        style_header_cell(cell)

    selected_metrics = [
        "Total Labour Cost",
        "Total Overtime Hours",
        "Coverage Rate",
        "Understaffed Shifts",
        "Average Preference Score",
        "Fairness Score",
    ]

    comparison_display = comparison.loc[
        comparison["display_name"].isin(selected_metrics)
    ].copy()

    for row_offset, (_, row) in enumerate(comparison_display.iterrows(), start=16):
        values = [
            row["display_name"],
            row["baseline_value"],
            row["optimized_value"],
            row["absolute_change"],
            row["percent_change"],
            row["interpretation"],
        ]

        for col_index, value in enumerate(values, start=1):
            cell = ws.cell(row=row_offset, column=col_index, value=value)
            style_body_cell(cell)

            if col_index == 6 and value == "Improved":
                cell.fill = PatternFill("solid", fgColor=LIGHT_GREEN_FILL)

    ws.freeze_panes = "A3"
    autofit_columns(ws)


def create_weekly_calendar_sheet(wb: Workbook, optimized_schedule: pd.DataFrame) -> None:
    """Create weekly calendar view."""

    ws = wb.create_sheet("Weekly Calendar")

    ws.merge_cells("A1:H1")
    ws["A1"] = "Optimized Weekly Schedule Calendar"
    style_title_cell(ws["A1"])
    ws.row_dimensions[1].height = 28

    schedule = optimized_schedule.copy()
    schedule["date"] = pd.to_datetime(schedule["date"])

    week_numbers = sorted(schedule["week_number"].unique())

    current_row = 3

    for week_number in week_numbers:
        week_schedule = schedule.loc[schedule["week_number"] == week_number].copy()

        ws.merge_cells(start_row=current_row, start_column=1, end_row=current_row, end_column=8)
        ws.cell(row=current_row, column=1, value=f"Week {week_number}")
        style_title_cell(ws.cell(row=current_row, column=1))
        current_row += 1

        dates = sorted(week_schedule["date"].unique())

        headers = ["Site / Shift"] + [
            pd.to_datetime(date_value).strftime("%a %b %d")
            for date_value in dates
        ]

        for col_index, header in enumerate(headers, start=1):
            cell = ws.cell(row=current_row, column=col_index, value=header)
            style_header_cell(cell)

        current_row += 1

        sites = sorted(week_schedule["site_id"].unique())
        shift_types = ["Morning", "Evening", "Night"]

        for site_id in sites:
            for shift_type in shift_types:
                row_label = f"{site_id} — {shift_type}"
                ws.cell(row=current_row, column=1, value=row_label)
                style_header_cell(ws.cell(row=current_row, column=1))

                for col_index, date_value in enumerate(dates, start=2):
                    date_value = pd.to_datetime(date_value)

                    cell_schedule = week_schedule.loc[
                        (week_schedule["site_id"] == site_id)
                        & (week_schedule["shift_type"] == shift_type)
                        & (week_schedule["date"] == date_value)
                    ]

                    if cell_schedule.empty:
                        cell_value = ""
                    else:
                        employee_lines = []

                        for _, assignment in cell_schedule.iterrows():
                            employee_lines.append(
                                f"{assignment['employee_name']} ({assignment['employee_id']})"
                            )

                        cell_value = "\n".join(employee_lines)

                    cell = ws.cell(row=current_row, column=col_index, value=cell_value)
                    style_body_cell(cell)
                    cell.alignment = Alignment(vertical="top", wrap_text=True)

                    if shift_type == "Night" and cell_value:
                        cell.fill = PatternFill("solid", fgColor=LIGHT_YELLOW_FILL)

                ws.row_dimensions[current_row].height = 65
                current_row += 1

            current_row += 1

        current_row += 2

    ws.freeze_panes = "B5"
    ws.column_dimensions["A"].width = 24

    for col_index in range(2, 9):
        ws.column_dimensions[get_column_letter(col_index)].width = 28


def create_dataframe_sheet(
    wb: Workbook,
    sheet_name: str,
    df: pd.DataFrame,
    table_name: str,
) -> None:
    """Create a worksheet from a dataframe."""

    ws = wb.create_sheet(sheet_name)

    for col_index, column_name in enumerate(df.columns, start=1):
        cell = ws.cell(row=1, column=col_index, value=column_name)
        style_header_cell(cell)

    for row_index, row in enumerate(df.itertuples(index=False), start=2):
        for col_index, value in enumerate(row, start=1):
            cell = ws.cell(row=row_index, column=col_index, value=value)
            style_body_cell(cell)

    last_row = len(df) + 1
    last_col = len(df.columns)
    end_cell = f"{get_column_letter(last_col)}{last_row}"

    if len(df) > 0 and last_col > 0:
        add_table(ws, table_name, "A1", end_cell)

    ws.freeze_panes = "A2"
    autofit_columns(ws)


def create_employee_hours_sheet(wb: Workbook, optimized_schedule: pd.DataFrame) -> None:
    """Create employee hours summary sheet."""

    employee_hours = (
        optimized_schedule.groupby(["employee_id", "employee_name", "required_role"])
        .agg(
            total_hours=("assigned_hours", "sum"),
            total_cost=("assignment_cost", "sum"),
            overtime_hours=("overtime_hours", "sum"),
            average_preference_score=("preference_score", "mean"),
            shift_count=("shift_id", "count"),
        )
        .reset_index()
    )

    employee_hours["total_cost"] = employee_hours["total_cost"].round(2)
    employee_hours["average_preference_score"] = employee_hours[
        "average_preference_score"
    ].round(2)

    employee_hours = employee_hours.sort_values(
        ["required_role", "total_hours"],
        ascending=[True, False],
    )

    create_dataframe_sheet(
        wb=wb,
        sheet_name="Employee Hours",
        df=employee_hours,
        table_name="EmployeeHoursTable",
    )


# -----------------------------
# Main
# -----------------------------

def main() -> None:
    """Create final Excel workbook."""

    print("Creating final workforce schedule Excel workbook...")

    data = load_data()

    wb = Workbook()

    # Remove default sheet
    default_sheet = wb.active
    wb.remove(default_sheet)

    create_executive_summary_sheet(wb, data)

    create_weekly_calendar_sheet(
        wb=wb,
        optimized_schedule=data["optimized_schedule"],
    )

    create_dataframe_sheet(
        wb=wb,
        sheet_name="Optimized Schedule",
        df=data["optimized_schedule"],
        table_name="OptimizedScheduleTable",
    )

    create_employee_hours_sheet(
        wb=wb,
        optimized_schedule=data["optimized_schedule"],
    )

    create_dataframe_sheet(
        wb=wb,
        sheet_name="Contract Utilization",
        df=data["contract_summary"],
        table_name="ContractUtilizationTable",
    )

    create_dataframe_sheet(
        wb=wb,
        sheet_name="Scenario Summary",
        df=data["scenario_summary"],
        table_name="ScenarioSummaryTable",
    )

    wb.save(OUTPUT_FILE)

    print(f"Saved final Excel workbook: {OUTPUT_FILE}")
    print("\nWorkbook sheets created:")
    for sheet_name in wb.sheetnames:
        print(f"- {sheet_name}")

    print("\nFinal schedule workbook complete.")


if __name__ == "__main__":
    main()