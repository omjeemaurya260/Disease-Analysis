# Excel analysis workbook

Run the Python pipeline, install the project requirements, then create the workbook:

```powershell
python -m pip install -r requirements.txt
python src\data_collection.py
python src\data_cleaning.py
python src\analysis.py
python src\create_excel_workbook.py
```

The generated `disease_analysis.xlsx` contains a dashboard, the cleaned fact table, monthly trends, and latest region KPIs. It is designed to be pivot-ready; the workbook-generation library does not create native Excel Power Query connections or PivotTable slicers.

## Add the requested Power Query, PivotTables, and slicers

1. In Excel, select **Data > Get Data > From Text/CSV** and import `data/raw/state_wise_daily.csv`.
2. Choose **Transform Data**. Set date columns to Date, daily count columns to whole number, and remove duplicate `Date_YMD` + `Status` records only after reviewing them.
3. The raw source is in a wide format. In Power Query, select `Date`, `Date_YMD`, and `Status`, then choose **Transform > Unpivot Other Columns**. Rename `Attribute` to `Region_Code` and `Value` to `Count`.
4. Pivot the `Status` column, using `Count` as the values column. Keep negative corrections; do not replace them with zero.
5. Load the cleaned query to a worksheet or the Data Model. Create PivotTables for monthly cases, state/UT cases and deaths, and latest recovery/fatality rates.
6. Add **Insert > Slicer** controls for date and region to each relevant PivotTable, then use **Report Connections** to connect them to the dashboard PivotTables.
7. Keep the `TT` India aggregate separate from state/UT rankings to prevent double counting.

The generated workbook provides cross-checkable results from the same cleaned CSV. Formula totals are evaluated by Excel when the workbook is opened.
