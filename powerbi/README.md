# Power BI Dashboard: Disease Trend Analysis

This guide builds the four-page report in Power BI Desktop from the existing cleaned CSV. It does not replace the Python pipeline or alter its data. The source CSV has 23,283 region/date rows, 14 columns, and daily coverage from **14 March 2020 through 31 October 2021**.

> **Power BI Desktop is not installed in the current environment, so no `.pbix` or genuine Power BI screenshots were created.** Follow the steps below on Windows, save the report as `powerbi/disease_dashboard.pbix`, then save screenshots under `powerbi/screenshots/`.

## Files and verified source facts

- Data: `data/clean/covid_india_state_daily.csv`
- Measures: `powerbi/measures.dax`
- Python reference KPIs: `reports/kpis.json`
- Quality report: `reports/data_quality_log.csv`
- The CSV fields and types are:

  | Field | Type |
  |---|---|
  | `Date` | Date |
  | `Country`, `Region`, `Region_Code`, `Region_Type` | Text |
  | `Daily_Confirmed`, `Daily_Recovered`, `Daily_Deaths` | Whole number |
  | `Cumulative_Confirmed`, `Cumulative_Recovered`, `Cumulative_Deaths` | Whole number |
  | `Seven_Day_Avg_Confirmed`, `Recovery_Rate_Pct`, `Case_Fatality_Rate_Pct` | Decimal number |

- `Region_Type` has 37 `STATE_UT` regions, one `COUNTRY` row (`TT` / India), and one `OTHER` row (`UN` / Unassigned).
- National cumulative values are the sum of daily reports for the available period. The source includes negative retrospective corrections.

## 1. Import and prepare the CSV

1. Open **Power BI Desktop**.
2. Select **Home > Get data > Text/CSV**.
3. Browse to `Disease Analysis\data\clean\covid_india_state_daily.csv`, then choose **Open**.
4. In the preview, confirm the header row is recognized. Select **Transform Data**.
5. In Power Query, select `Date`; use **Data type > Date** (not Date/Time). If prompted, select **Replace current**.
6. Confirm `Country`, `Region`, `Region_Code`, and `Region_Type` are **Text**.
7. Confirm the three daily and three cumulative fields are **Whole Number**; the moving average and two rate fields are **Decimal Number**.
8. Do not remove rows, replace negative values with zero, or filter out the `TT` row. Do not replace blank moving averages with zero.
9. In the Query Settings pane, rename the query to **COVID**.
10. Select **Home > Close & Apply**.
11. In the Fields/Data pane, confirm the table is named `COVID`.

## 2. Create and configure the date dimension

1. Select **Modeling > New table** and enter:

   ```DAX
   DateTable =
   CALENDAR (
       MIN ( COVID[Date] ),
       MAX ( COVID[Date] )
   )
   ```

2. Select `DateTable`, then choose **Table tools > Mark as date table > Mark as date table**. Select `DateTable[Date]` and confirm.
3. Add each column with **Table tools > New column**:

   ```DAX
   Year = YEAR ( DateTable[Date] )
   ```

   ```DAX
   Month Number = MONTH ( DateTable[Date] )
   ```

   ```DAX
   Month = FORMAT ( DateTable[Date], "MMM" )
   ```

   ```DAX
   Year Month = FORMAT ( DateTable[Date], "yyyy-MM" )
   ```

   ```DAX
   Year Month Sort = YEAR ( DateTable[Date] ) * 100 + MONTH ( DateTable[Date] )
   ```

   ```DAX
   Week Start = DateTable[Date] - WEEKDAY ( DateTable[Date], 2 ) + 1
   ```

4. Select `DateTable[Month]`, then **Column tools > Sort by column > Month Number**.
5. Select `DateTable[Year Month]`, then **Column tools > Sort by column > Year Month Sort**.
6. Switch to **Model view**. Drag `DateTable[Date]` to `COVID[Date]`.
7. In the relationship dialog, confirm:
   - Cardinality: **One to many (1:*)**, `DateTable` on the one side.
   - Cross-filter direction: **Single**.
   - Make this relationship active: **Checked**.
8. In Model view, verify the `1` appears beside DateTable and `*` beside COVID.

Use only `DateTable` fields for chart axes and date slicers. This lets rolling averages reach the six days before the selected date range.

## 3. Add and format the measures

1. Select the `COVID` table in the Fields/Data pane.
2. Select **Modeling > New measure**.
3. Copy one measure at a time from `powerbi/measures.dax`. Each definition begins with its measure name and `=`.
4. Repeat for all measures. Do not paste the whole file as a single DAX expression.
5. Select each rate measure and choose **Measure tools > Format > Percentage**. Set 2–4 decimal places as appropriate.
6. Format counts with thousands separators and zero decimal places. Format seven-day averages with two decimal places.

National measures explicitly use `Region_Code = "TT"` and ignore region filters. Region measures preserve the selected region and require `Region_Type = "STATE_UT"`. They therefore do not include the India aggregate in state comparisons. Regional rollups may differ slightly from the India row, matching the source quality report.

`Seven Day Average` and `Region Seven Day Average` use exactly the current date and the previous six calendar days, matching Python's seven-day rolling average. `DIVIDE` returns blank when the confirmed-case denominator is zero. Negative corrections and rates above 100% remain visible; no measure clamps or hides them.

## 4. Set a consistent report theme

1. In **View > Themes**, choose a light theme or **Customize current theme**.
2. Use a white or very light gray page background, dark navy headings, blue for cases, teal for the moving average, green for recoveries, and red for deaths.
3. Use a consistent font such as Segoe UI. Keep titles, card sizes, and page margins aligned.
4. For each page, use **Format page > Canvas settings** and choose a consistent 16:9 canvas.
5. Add a text box near the bottom of every page with this note:

   > Historical reported data, not a live COVID-19 surveillance feed. Cumulative totals cover only 14 Mar 2020–31 Oct 2021. Reported values can include retrospective corrections, including negative daily adjustments.

6. Add a smaller source caption: **Source: COVID19-India state-wise daily dataset (CC BY 4.0).**
7. Add a date slicer to each page. Choose **Slicer**, add `DateTable[Date]`, and set the slicer type to **Between**. Use **View > Sync slicers** if the date selection should remain aligned across pages.

## 5. Page 1 — National Overview

Rename the first page **National Overview**.

1. Add five **Card (new)** visuals using:
   - `[Confirmed Cases]`
   - `[Recovered Cases]`
   - `[Deaths]`
   - `[Recovery Rate %]`
   - `[Case Fatality Rate %]`
2. Add a **Line chart**:
   - X-axis: `DateTable[Date]`
   - Y-axis: `[Daily Cases]` and `[Seven Day Average]`.
   - Title: **India — Daily confirmed cases and seven-day average**
3. Add two **Line charts**:
   - X-axis: `DateTable[Date]`; Y-axis: `[Daily Recoveries]` on one and `[Daily Deaths]` on the other.
   - Use green for recoveries and red for deaths.
4. Add a **Clustered column chart** for monthly confirmed cases:
   - X-axis: `DateTable[Year Month]`
   - Y-axis: `[Daily Cases]`
   - Title: **India — Monthly confirmed reports**
5. Add another **Clustered column chart** for monthly recoveries and deaths:
   - X-axis: `DateTable[Year Month]`
   - Y-axis: `[Daily Recoveries]`, `[Daily Deaths]`
   - Use green for recoveries and red for deaths.
6. Arrange the daily trend charts side-by-side below the main cases chart; use a second row for the monthly charts. If the page feels crowded, move monthly charts to the trend page. Add the date slicer and data-source/limitations notes. National cards always use the source's `TT` aggregate, even if a Region slicer is later added elsewhere.

With the full date range selected, expected cards are 34,284,758 confirmed, 33,661,182 recovered, 458,475 deaths, 98.1812% recovery rate, and 1.3373% case fatality rate. When a date range is narrowed, the cards show the cumulative values on its last selected date.

## 6. Page 2 — State-wise Analysis

1. Add a new page and name it **State-wise Analysis**.
2. Add a **page filter** using `COVID[Region_Type]`; keep only **STATE_UT**. Do not set `TT` as a state.
3. Add slicers for `COVID[Region]` and `DateTable[Date]`. The region slicer should list only state/UT values because of the page filter.
4. Create two **Clustered bar charts**:
   - Y-axis: `COVID[Region]`; X-axis: `[Region Confirmed Cases]` or `[Region Deaths]`.
   - In each visual's Filters pane, set `COVID[Region]` filter type to **Top N**, enter **10**, set **By value** to the matching measure, and select **Apply filter**.
5. Add bar charts for `[Region Recovery Rate %]` and `[Region Case Fatality Rate %]` by `COVID[Region]`. Keep the actual source-derived rates, including rates above 100%; the accompanying note should explain anomalies.
6. Optional map: add a **Map** or **Azure Maps** visual, set Location to `COVID[Region]`, and use `[Region Confirmed Cases]` for bubble size/color. Set the country context to India if available. Map support may be disabled by tenant policy; the state bar charts remain the reliable comparison.
7. Add page navigation buttons as described below.

## 7. Page 3 — Disease Trend Analysis

1. Add a new page and name it **Disease Trend Analysis**.
2. Set the page filter `COVID[Region_Type]` to **STATE_UT**.
3. Add a date slicer with `DateTable[Date]` and a region slicer with `COVID[Region]`.
4. Add these visuals:
   - Line chart: `DateTable[Date]` and `[Region Daily Cases]`.
   - Line chart: `DateTable[Date]` and `[Region Daily Recoveries]`.
   - Line chart: `DateTable[Date]` and `[Region Daily Deaths]`.
   - Line chart: `DateTable[Date]` and `[Region Seven Day Average]`.
   - Clustered column chart: `DateTable[Week Start]` and `[Region Daily Cases]`.
   - Clustered column chart: `DateTable[Year Month]` and `[Region Daily Cases]`.
5. Format recovery lines green and death lines red. Sort week/month axes ascending. Add descriptive titles such as **Selected region — weekly confirmed reports**.

The region measures respect the region slicer. If multiple regions are selected, the chart displays the sum of those state/UT reports; it will not substitute the India `TT` row.

## 8. Page 4 — Region Detail drill-through

1. Add a new page and name it **Region Detail**.
2. In the **Drill through** well in the Visualizations pane, add `COVID[Region]`. Keep **Keep all filters** enabled.
3. Set a page filter `COVID[Region_Type] = STATE_UT`.
4. Add a Card with `[Selected Region Name]`, plus cards for:
   - `[Region Confirmed Cases]`
   - `[Region Recoveries]`
   - `[Region Deaths]`
   - `[Region Recovery Rate %]`
   - `[Region Case Fatality Rate %]`
5. Add line charts with `DateTable[Date]` against `[Region Daily Cases]`, `[Region Daily Recoveries]`, `[Region Daily Deaths]`, and `[Region Seven Day Average]`. Use green for recoveries and red for deaths.
6. Add a **Back** button using **Insert > Buttons > Back**.
7. To test drill-through, return to **State-wise Analysis**, right-click a state/UT bar, choose **Drill through > Region Detail**, and confirm the title/cards match that region. Use the Back button to return.

## 9. Add page navigation and tooltips

1. Choose **Insert > Buttons > Navigator > Page navigator**. Place the navigator consistently near the top of each page.
2. For each chart, use **Format visual > General > Tooltips** and keep tooltips on. Include the date, selected region, and the relevant count/rate measure.
3. For each page, clear the slicers to the intended default state, open **View > Bookmarks**, choose **Add**, rename the bookmark to `Reset filters - <page name>`, and ensure the bookmark's **Data** option is on. Insert a button, turn **Action** on, set **Type** to **Bookmark**, and choose the matching reset bookmark. Repeat per page so one click on **Reset filters** restores that page's default slicer selections.
4. Use **Format > Edit interactions** to confirm slicers and charts cross-filter the relevant visuals. Set interactions to **None** only where filtering would be misleading (for example, Region slicers should not alter national `TT` KPI cards).
5. Use clear axis titles and thousands separators. Keep the report to the requested charts and cards to avoid overcrowding.

## 10. Validate the report against Python

Use the full date range and validate the national measures on **National Overview**:

| Validation | Expected |
|---|---:|
| Latest date | 31 October 2021 |
| Confirmed cumulative | 34,284,758 |
| Recovered cumulative | 33,661,182 |
| Deaths cumulative | 458,475 |
| Latest day confirmed | 12,907 |
| Latest day recovered | 13,152 |
| Latest day deaths | 251 |
| Latest seven-day average | 13,724.43 |
| Peak seven-day average | 392,331.29 on 8 May 2021 |

To check latest daily values, set the date slicer to **31 October 2021** and inspect the three daily measures. To check the peak, put `[Seven Day Average]` and `DateTable[Date]` in a table visual, sort the average descending, and confirm the first row is **8 May 2021** with **392,331.29**. Remove the temporary validation table afterward if it is not useful in the presentation.

The source quality report should remain consistent with Python: **58 negative daily corrections**, **3 regional-total discrepancies**, and **94 recovery-rate observations outside 0–100%**. Do not hardcode the expected figures into measures or visual values; they are validation references only.

## 11. Save report and screenshots

1. Select **File > Save as**.
2. Save to `Disease Analysis\powerbi\disease_dashboard.pbix`.
3. For each report page, use **Power BI Desktop > Copy page as image** if available, or maximize the report canvas and use **Windows + Shift + S**.
4. Save genuine screenshots as:
   - `powerbi/screenshots/national_overview.png`
   - `powerbi/screenshots/state_wise_analysis.png`
   - `powerbi/screenshots/disease_trend_analysis.png`
   - `powerbi/screenshots/region_detail.png`
   - `powerbi/screenshots/drill_through_demo.png` (capture immediately after drilling from a state visual)
   - `powerbi/screenshots/filtered_dashboard.png` (show a non-default date and region selection)
5. Open the saved `.pbix` once more and verify all four pages, visuals, slicers, cross-filtering, reset buttons, and drill-through still work.

## Limitations

- The dataset is historical, not live.
- Cumulative totals cover only the available data period beginning 14 March 2020.
- Negative daily values are retrospective source corrections and remain in calculations.
- State/UT rollups differ from the India aggregate on three source dates.
- Some source-derived recovery rates exceed 100%; the report preserves these values and the data quality note explains them.
- `DD` is retained as a separate legacy series in the source cleaning; review its geographic interpretation before presenting it as a current administrative region.
