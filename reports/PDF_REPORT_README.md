# Disease Trend Analysis – COVID-19 in India: PDF Report Documentation

## Overview & Power BI Status

This directory contains the submission-ready analytical report **`Disease_Trend_Analysis_PowerBI_Report.pdf`** for the **Disease Trend Analysis – COVID-19 in India** project.

During pre-generation inspection of `powerbi/`:
- `powerbi/disease_dashboard.pbix` did **not** exist.
- `powerbi/disease_dashboard.pdix.pbix` existed (1,493,398 bytes), and inspecting its internal zip package (`Report/definition/pages/`) confirmed that while the `COVID` and `DateTable` model tables were present in `DiagramLayout`, the report canvas contained only a single blank page (`Page 1`) with **zero visuals**.

Because a complete four-page Power BI Desktop dashboard does not yet exist in the `.pbix`, this PDF was **not** exported from Power BI Desktop and does not claim to be a Power BI export. Instead, it is an independent **Analytical Report** structured around the four dashboard sections defined in `powerbi/README.md` and `powerbi/measures.dax`, generated directly from the verified project datasets and existing visualizations.

## Source Files Used

- **Cleaned Fact Dataset:** `data/clean/covid_india_state_daily.csv` (23,283 rows, 14 columns, 597 days from `2020-03-14` to `2021-10-31`, 39 regions)
- **Source Provenance:** `data/raw/source_metadata.json` (`COVID19-India state_wise_daily.csv`, CC BY 4.0)
- **Verified KPIs:** `reports/kpis.json`
- **Aggregations & Logs:** `reports/monthly_trends.csv`, `reports/weekly_trends.csv`, `reports/data_quality_log.csv`, `reports/test_results.csv`
- **Documentation & DAX Spec:** `reports/academic_report.md`, `powerbi/README.md`, `powerbi/measures.dax`

## Charts Included

### Existing Baseline Charts (`reports/charts/`)
- `daily_confirmed_cases.png` — National daily confirmed cases curve
- `seven_day_average.png` — National seven-day moving average curve
- `monthly_trends.png` — Monthly confirmed vs. recovered comparison
- `region_confirmed_cases.png` — Top 10 states/UTs by cumulative confirmed cases
- `region_deaths.png` — Top 10 states/UTs by cumulative deaths
- `region_recovery_rate.png` — Top 10 states/UTs by recovery rate (preserving >100% anomaly)
- `region_case_fatality_rate.png` — Top 10 states/UTs by case fatality rate

### Supporting Charts Generated (`reports/charts/supporting/`)
- `national_daily_confirmed_7d.png` — Combined national daily confirmed & 7-day moving average with Wave 1 (`93,278.14` on 17 Sep 2020) and Wave 2 (`392,331.29` on 8 May 2021) peak callouts
- `national_daily_recoveries_deaths.png` — Synchronized daily recoveries (peak `422,391` on 17 May 2021) and daily deaths (peak `6,139` on 9 Jun 2021)
- `monthly_confirmed_recovered_deaths.png` — Dual-panel monthly confirmed, recovered, and deaths bar charts
- `weekly_trends_combined.png` — 86 ISO weeks (`2020-W11` to `2021-W43`) weekly confirmed bars and deaths line (peak `2021-W18` at `2,742,684` confirmed)
- `peak_wave2_spotlight.png` — March–June 2021 Wave 2 zoom showing confirmed, 7-day average, recovery, and mortality phase lag
- `state_top10_comparison.png` — Top 10 states confirmed vs. recovered volume alongside Case Fatality Rate (%)
- `region_detail_maharashtra.png` — Maharashtra (`MH`) daily/7-day average, cumulative trajectory, and daily recoveries/deaths
- `region_detail_kerala.png` — Kerala (`KL`) daily/7-day average, cumulative trajectory, and daily recoveries/deaths

## How the PDF Was Generated

1. All supporting charts were generated at 180 DPI via Python (`pandas` + `matplotlib`) directly from `data/clean/covid_india_state_daily.csv`, `reports/monthly_trends.csv`, and `reports/weekly_trends.csv`, styled in the dark blue / teal / white / light-grey palette.
2. A self-contained 13-page A4 HTML/CSS layout was assembled:
   - **Page 1:** Academic cover page (`DISEASE TREND ANALYSIS – COVID-19 IN INDIA`, student Name & Roll No., clickable GitHub repository link; no charts/explanations).
   - **Page 2:** Abstract, Introduction & Problem Statement, Objectives & Scope, and Power BI Provenance Disclosure.
   - **Page 3:** Table of Contents (`Pages 1–13`), Methodology & Executive Highlights.
   - **Pages 4–13:** National Overview, State-wise Analysis, Disease Trend Analysis, Region Detail, Data Quality & KPI Validation, and Conclusion & References.
3. The HTML report was rendered to `reports/Disease_Trend_Analysis_PowerBI_Report.pdf` using headless Google Chrome (`--headless=new --no-pdf-header-footer --print-to-pdf`).
4. The resulting PDF was validated with `pypdf` (13-page count, clickable GitHub `/URI` annotation, text readability, and KPI verification against `reports/kpis.json`) and visual page-render inspection.
