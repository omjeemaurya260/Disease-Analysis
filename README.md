# Disease Trend Analysis – COVID-19 in India

A reproducible data analytics project for exploring reported COVID-19 cases, recoveries, and deaths across India and its states/union territories.

## Data source and coverage

The project uses the [COVID19-India state-wise daily CSV](https://data.covid19india.org/csv/latest/state_wise_daily.csv), documented in the [COVID19-India data repository](https://github.com/covid19india/data). The repository identifies its data licence as **CC BY 4.0** in `LICENSE_DATA`; retain attribution and indicate modifications when reusing the dataset.

The live endpoint was verified to have columns `Date`, `Date_YMD`, `Status`, and state/region codes (including `TT` for India), with coverage from **2020-03-14 through 2021-10-31**. It is historical archived data, not a live surveillance feed. The calculated cumulative values begin at the dataset's first date and therefore are not full-pandemic totals.

## Architecture

1. `src/data_collection.py` downloads the source and records provenance/hash metadata.
2. `src/data_cleaning.py` validates, unpivots, normalizes statuses, computes derived metrics, and writes a data-quality log.
3. `src/analysis.py` creates KPI JSON, weekly/monthly summaries, and validation results.
4. `src/visualization.py` generates seven charts.
5. Oracle SQL scripts model the cleaned daily facts with date, region, and country dimensions.
6. Excel and Power BI use `data/clean/covid_india_state_daily.csv` as their shared fact source.

`TT` is the India aggregate and is kept separate from state/UT rankings. `UN` means unassigned. `DD` is retained as a separate legacy series. Negative daily corrections are preserved and logged.

## Project structure

```text
Disease Analysis/
├── data/
│   ├── raw/                     # Downloaded source and provenance metadata
│   └── clean/                   # Normalized state/date facts
├── notebooks/
│   └── disease_analysis.ipynb
├── src/
│   ├── data_collection.py
│   ├── data_cleaning.py
│   ├── analysis.py
│   ├── visualization.py
│   └── create_excel_workbook.py
├── sql/
│   ├── schema.sql
│   ├── load.sql
│   ├── queries.sql
│   └── views.sql
├── powerbi/
│   ├── README.md
│   ├── measures.dax
│   └── screenshots/
├── excel/
│   ├── README.md
│   └── disease_analysis.xlsx
├── reports/
│   ├── academic_report.md
│   ├── charts/
│   ├── kpis.json
│   ├── data_quality_log.csv
│   └── test_results.csv
├── tests/
│   └── test_pipeline.py
├── requirements.txt
└── .gitignore
```

## Setup and run

Use Python 3.10 or later. From the project root in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python src\data_collection.py
python src\data_cleaning.py
python src\analysis.py
python src\visualization.py
python src\create_excel_workbook.py
python -m pytest
```

The collection step requires internet access. Later steps use the downloaded CSV and can run offline. Outputs are generated from real source data; no sample healthcare values are embedded.

## Cleaning and validation

- Required date/status fields and source-code mappings are checked.
- Exact duplicate source rows are removed and logged; conflicting date/status duplicates are rejected.
- Blank/non-numeric daily values are logged and set to zero; verify the data-quality log before using results.
- Negative daily values are retrospective reporting corrections and are retained.
- The source India total (`TT`) is not replaced by a sum of state totals. Small source discrepancies are logged.
- Seven-day averages require seven consecutive calendar days.

## KPIs

- **Cumulative totals:** signed sum of reported daily values from the first source date.
- **Daily values:** source reported count for each date/status/region.
- **Seven-day moving average:** mean daily confirmed reports for the date and prior six calendar days.
- **Recovery rate:** cumulative recoveries / cumulative confirmed × 100.
- **Case fatality rate:** cumulative deaths / cumulative confirmed × 100.
- Zero denominators produce blank/undefined rates; negative daily corrections remain signed.

Actual findings are generated in `reports/kpis.json`. Always cite its coverage and source hash, and don't present cumulative values as full-pandemic totals.

### Findings from the verified source snapshot

The downloaded file covers 2020-03-14 to 2021-10-31. In this window, the India (`TT`) daily reports sum to 34,284,758 confirmed cases, 33,661,182 recoveries, and 458,475 deaths. These are signed sums of this dataset's daily reports, not a claim of full-pandemic totals.

- The highest seven-day average was 392,331.29 reported cases on 2021-05-08.
- On the final source date, 2021-10-31, the India row reported 12,907 confirmed cases, 13,152 recoveries, and 251 deaths.
- Maharashtra and Kerala had the highest cumulative confirmed reports among the state/UT rows: 6,611,078 and 4,968,657 respectively.
- Among rates within 0–100%, Arunachal Pradesh had the highest recovery rate (99.3074%) and Punjab the highest case fatality rate (2.7488%) on the final date.
- Three dates show differences between the India aggregate and the sum of regional values (including unassigned); the source India total is preserved.
- The source contains 58 negative daily corrections. They are retained as reported.
- There are 94 region/date recovery-rate observations outside 0–100%; the latest is 100.1613% for Dadra and Nagar Haveli and Daman and Diu. These ratios are flagged and not clipped, so they should not be presented as valid rates without further reconciliation.

The values above were calculated from the exact downloaded CSV recorded in `data/raw/source_metadata.json`; rerunning against a changed endpoint may produce different results.

## Oracle SQL

1. Run `sql/schema.sql` in Oracle SQL Developer (Oracle Database 12c+).
2. Import `data/clean/covid_india_state_daily.csv` into `STG_COVID` using the mapping described at the top of `sql/load.sql`; parse `Date` with `YYYY-MM-DD`.
3. Run `sql/load.sql`, then `sql/views.sql`.
4. Run the nine examples in `sql/queries.sql`.

The schema uses `FACT_COVID` with `DIM_DATE`, `DIM_REGION`, and `DIM_COUNTRY`. `DD` is not merged into another code; see the data limitation below.

## Excel

[`excel/disease_analysis.xlsx`](excel/disease_analysis.xlsx) is generated by `src/create_excel_workbook.py`. It contains a dashboard with charts, monthly summary, region summary, and a filterable cleaned-data table. See [excel/README.md](excel/README.md) for Power Query transformation, PivotTables, and slicer instructions. Native Power Query connections and PivotTable slicers need to be added in Excel.

## Power BI

See [powerbi/README.md](powerbi/README.md) and [powerbi/measures.dax](powerbi/measures.dax) for the four-page dashboard, model, measures, slicer/reset controls, and drill-through instructions. The pages are National Overview, State-wise Analysis, Disease Trend Analysis, and Region Detail. Power BI Desktop is not installed in the current environment, so the `.pbix` and genuine screenshots remain pending; do not treat the documentation as a completed report. After creating and validating it, save the `.pbix` as `powerbi/disease_dashboard.pbix` and capture the six screenshots listed in [powerbi/screenshots/README.md](powerbi/screenshots/README.md).

## Limitations and academic report

- Archived source data ends 2021-10-31 and starts 2020-03-14; earlier pandemic values are outside this dataset's daily coverage.
- Reports can be delayed, revised, or corrected; observed daily increases are not necessarily infection-onset dates.
- India and state totals may differ slightly on some dates.
- `DD` represents the legacy Daman and Diu series; check geography with the instructor before grouping it as a current UT.
- Data quality and test-result files describe the last run and should be regenerated after updating the source.

The academic write-up is in [reports/academic_report.md](reports/academic_report.md).
