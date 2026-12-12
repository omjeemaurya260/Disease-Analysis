"""Build a pivot-ready Excel dashboard workbook from the cleaned CSV."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CLEAN_FILE = PROJECT_ROOT / "data" / "clean" / "covid_india_state_daily.csv"
OUTPUT_FILE = PROJECT_ROOT / "excel" / "disease_analysis.xlsx"


def create_workbook(
    clean_path: Path = CLEAN_FILE, output_path: Path = OUTPUT_FILE
) -> Path:
    """Create dashboard and pivot-ready data sheets in an XLSX workbook."""
    data = pd.read_csv(clean_path, parse_dates=["Date"])
    india = data.loc[data["Region_Code"] == "TT"].sort_values("Date")
    if india.empty:
        raise ValueError("Cleaned data has no India (TT) aggregate rows.")

    latest_date = data["Date"].max()
    regions = data.loc[
        (data["Date"] == latest_date) & data["Region_Type"].eq("STATE_UT"),
        [
            "Region",
            "Cumulative_Confirmed",
            "Cumulative_Recovered",
            "Cumulative_Deaths",
            "Recovery_Rate_Pct",
            "Case_Fatality_Rate_Pct",
        ],
    ].sort_values("Cumulative_Confirmed", ascending=False)
    monthly = (
        india.assign(Month=india["Date"].dt.to_period("M").astype(str))
        .groupby("Month", as_index=False)
        .agg(
            Confirmed=("Daily_Confirmed", "sum"),
            Recovered=("Daily_Recovered", "sum"),
            Deaths=("Daily_Deaths", "sum"),
        )
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(output_path, engine="openpyxl", date_format="yyyy-mm-dd") as writer:
        data.to_excel(writer, sheet_name="COVID_Data", index=False, na_rep="")
        monthly.to_excel(writer, sheet_name="Monthly Trends", index=False)
        regions.to_excel(writer, sheet_name="Region Summary", index=False)

    from openpyxl import load_workbook

    workbook = load_workbook(output_path)
    dashboard = workbook.create_sheet("Dashboard", 0)
    dashboard["A1"] = "Disease Trend Analysis – COVID-19 in India"
    dashboard["A1"].font = Font(size=18, bold=True, color="FFFFFF")
    dashboard["A1"].fill = PatternFill("solid", fgColor="0B3954")
    dashboard.merge_cells("A1:F1")
    dashboard["A2"] = f"Source coverage: {india['Date'].min():%Y-%m-%d} to {latest_date:%Y-%m-%d}"
    dashboard["A2"].font = Font(italic=True, color="555555")
    dashboard["A4"] = "KPI"
    dashboard["B4"] = "Latest value"
    for cell in dashboard[4][:2]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="087E8B")

    kpi_rows = [
        ("Confirmed cases", '=SUMIFS(COVID_Data[Cumulative_Confirmed],COVID_Data[Region_Code],"TT",COVID_Data[Date],MAX(COVID_Data[Date]))'),
        ("Recoveries", '=SUMIFS(COVID_Data[Cumulative_Recovered],COVID_Data[Region_Code],"TT",COVID_Data[Date],MAX(COVID_Data[Date]))'),
        ("Deaths", '=SUMIFS(COVID_Data[Cumulative_Deaths],COVID_Data[Region_Code],"TT",COVID_Data[Date],MAX(COVID_Data[Date]))'),
        ("Recovery rate", "=IFERROR(B6/B5,0)"),
        ("Case fatality rate", "=IFERROR(B7/B5,0)"),
    ]
    for row_number, (label, formula) in enumerate(kpi_rows, start=5):
        dashboard.cell(row_number, 1, label)
        dashboard.cell(row_number, 2, formula)
        dashboard.cell(row_number, 2).number_format = "0.00%" if row_number >= 8 else "#,##0"

    monthly_sheet = workbook["Monthly Trends"]
    monthly_chart = LineChart()
    monthly_chart.title = "Monthly reported COVID-19 cases"
    monthly_chart.y_axis.title = "Reported cases"
    monthly_chart.x_axis.title = "Month"
    monthly_chart.add_data(
        Reference(monthly_sheet, min_col=2, min_row=1, max_row=monthly_sheet.max_row),
        titles_from_data=True,
    )
    monthly_chart.set_categories(
        Reference(monthly_sheet, min_col=1, min_row=2, max_row=monthly_sheet.max_row)
    )
    monthly_chart.height = 8
    monthly_chart.width = 18
    dashboard.add_chart(monthly_chart, "A11")

    region_sheet = workbook["Region Summary"]
    region_chart = BarChart()
    region_chart.type = "bar"
    region_chart.title = "Top regions by cumulative cases"
    region_chart.x_axis.title = "Reported cases"
    region_chart.y_axis.title = "State / UT"
    region_chart.add_data(
        Reference(region_sheet, min_col=2, min_row=1, max_row=min(region_sheet.max_row, 11)),
        titles_from_data=True,
    )
    region_chart.set_categories(
        Reference(region_sheet, min_col=1, min_row=2, max_row=min(region_sheet.max_row, 11))
    )
    region_chart.height = 8
    region_chart.width = 18
    dashboard.add_chart(region_chart, "J11")

    covid_sheet = workbook["COVID_Data"]
    covid_sheet.freeze_panes = "A2"
    covid_sheet.auto_filter.ref = covid_sheet.dimensions
    table = Table(displayName="COVID_Data", ref=covid_sheet.dimensions)
    table.tableStyleInfo = TableStyleInfo(
        name="TableStyleMedium2",
        showFirstColumn=False,
        showLastColumn=False,
        showRowStripes=True,
        showColumnStripes=False,
    )
    covid_sheet.add_table(table)

    for sheet in (monthly_sheet, region_sheet):
        sheet.freeze_panes = "A2"
        sheet.auto_filter.ref = sheet.dimensions
    for sheet in workbook.worksheets:
        sheet.sheet_view.showGridLines = False
        for cell in sheet[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="0B3954")
        for column_index in range(1, sheet.max_column + 1):
            column_cells = list(sheet.iter_cols(min_col=column_index, max_col=column_index))[0]
            column_letter = get_column_letter(column_index)
            width = min(max(len(str(cell.value or "")) for cell in column_cells) + 2, 34)
            sheet.column_dimensions[column_letter].width = width
    dashboard.column_dimensions["A"].width = 28
    dashboard.column_dimensions["B"].width = 22
    dashboard["A2"].alignment = Alignment(wrap_text=True)
    workbook.calculation.fullCalcOnLoad = True
    workbook.calculation.forceFullCalc = True
    workbook.save(output_path)
    return output_path


if __name__ == "__main__":
    print(f"Created {create_workbook()}")
