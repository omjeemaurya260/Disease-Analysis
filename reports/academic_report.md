# Disease Trend Analysis – COVID-19 in India

## Abstract

This project uses archived state-wise COVID-19 daily reports to demonstrate data cleaning, KPI calculation, database design, and visualization. Python transforms the source CSV into a long-form daily fact table; SQL, Excel, and Power BI can use the same cleaned output. Numerical findings are generated from the downloaded source and recorded in `kpis.json`.

## Introduction and problem statement

Daily state-level reporting is difficult to compare directly in its original wide format. This project reshapes the reports, calculates trends and rates, and presents an auditable workflow that helps a student explore the pandemic's reported patterns.

## Objectives and scope

- Clean and validate state-wise reported cases, recoveries, and deaths.
- Calculate daily, cumulative, seven-day average, monthly, and weekly measures.
- Compare state/UT totals, recovery rates, and case fatality rates.
- Demonstrate a Python pipeline, Oracle star schema, Excel workflow, and Power BI dashboard design.

This analysis describes reported counts, not infection onset or an individual person's clinical outcome.

## Literature review and data source

- Dataset: [COVID19-India state-wise daily CSV](https://data.covid19india.org/csv/latest/state_wise_daily.csv).
- Project documentation: [COVID19-India data repository](https://github.com/covid19india/data).
- Data licence: Creative Commons Attribution 4.0 International (CC BY 4.0), as provided in the repository's `LICENSE_DATA`.
- Verified dataset columns: `Date`, `Date_YMD`, `Status`, and state/region code columns including `TT` (India aggregate).
- Verified coverage in the downloaded source: 2020-03-14 through 2021-10-31.

Retain attribution to COVID19-India and identify modifications when redistributing the dataset.

## Methodology

1. Download the source CSV and record its URL, retrieval time, coverage, and SHA-256 hash.
2. Validate required columns, date/status uniqueness, region codes, numeric values, and daily date continuity.
3. Unpivot state-code columns and pivot the three statuses into daily measures.
4. Retain negative reporting corrections and log them rather than clipping values.
5. Calculate cumulative values as the signed sum of the daily reports available in the dataset's time window.
6. Calculate seven-day moving averages, recovery rates, and case fatality rates; leave a rate undefined where the denominator is zero.
7. Store daily region facts with date, region, and country dimensions in Oracle.
8. Use the same clean CSV in Python charts, Excel, and Power BI to keep comparisons consistent.

## System design

The pipeline uses a source CSV layer, a normalized state/date fact dataset, an analysis/report layer, and presentation clients. Oracle represents this as `FACT_COVID` with `DIM_DATE`, `DIM_REGION`, and `DIM_COUNTRY`; Python, Excel, and Power BI read the same normalized CSV.

## KPI definitions

- **Reported cumulative confirmed/recovered/deaths:** Sum of the corresponding daily reports through the selected date, retaining negative corrections.
- **Daily cases/recoveries/deaths:** Values in the source's `Confirmed`, `Recovered`, and `Deceased` status rows for a date and region.
- **Seven-day average:** Arithmetic mean of reported daily confirmed values for the current date and previous six calendar days.
- **Recovery rate:** Cumulative reported recoveries ÷ cumulative reported confirmed × 100.
- **Case fatality rate:** Cumulative reported deaths ÷ cumulative reported confirmed × 100.
- **Weekly/monthly counts:** Sum of signed daily values by ISO week or calendar month.

## Implementation

Run the commands in the repository README. The run writes actual calculated values to `reports/kpis.json`, monthly and weekly tables, chart images, data-quality log, and check results. Do not copy values from an earlier run without recording the corresponding dataset hash.

## Results and discussion

For the downloaded source snapshot (2020-03-14 through 2021-10-31), the India (`TT`) daily reports sum to 34,284,758 confirmed cases, 33,661,182 recoveries, and 458,475 deaths. The highest seven-day average is 392,331.29 on 2021-05-08. On 2021-10-31, the source reports 12,907 confirmed cases, 13,152 recoveries, and 251 deaths.

Maharashtra (6,611,078) and Kerala (4,968,657) lead the state/UT rows in cumulative confirmed reports. The source's state-level totals differ from its India (`TT`) aggregate on three dates; the pipeline retains the source India total and records discrepancies in the quality log rather than applying a balancing adjustment. Derived recovery ratios above 100% are also flagged instead of being clipped. The reported totals are window sums, not full-pandemic totals, because the daily dataset starts on 2020-03-14.

Among final-date region rates within the expected 0–100% range, Arunachal Pradesh has the highest recovery rate (99.3074%) and Punjab the highest case fatality rate (2.7488%). The data-quality log identifies 94 region/date recovery-rate observations outside that range; the latest is 100.1613% for Dadra and Nagar Haveli and Daman and Diu. Treat these as reporting inconsistencies, not epidemiological conclusions.

## Testing

Run `python -m pytest`. Data validation outcomes from the most recent pipeline run are written to `reports/test_results.csv`. Oracle validation can be performed after loading by comparing fact-table record counts and daily national totals with the Python output.

## Limitations

- Source data is archived; the endpoint does not represent live surveillance.
- Coverage starts on 2020-03-14, so cumulative sums in the project start at this date and are not lifetime pandemic totals.
- Daily numbers are reported counts and can include delayed updates or retrospective negative corrections.
- State/UT totals can differ from the India aggregate on a small number of dates.
- `DD` is retained as a legacy Daman and Diu series; verify its administrative interpretation before presenting it as a current region.
- A `.pbix` file requires Power BI Desktop and must be saved manually using `powerbi/README.md`.

## Conclusion

The project provides a reproducible student-level workflow for cleaning and analyzing historical COVID-19 reports. Its outputs are traceable to a licensed public source and explicitly preserve data corrections and limitations.

## References

1. COVID19-India, “COVID19-India API / aggregated CSV data,” https://github.com/covid19india/data.
2. COVID19-India, “State-wise daily CSV,” https://data.covid19india.org/csv/latest/state_wise_daily.csv.
3. Creative Commons, “Attribution 4.0 International,” https://creativecommons.org/licenses/by/4.0/.

## Screenshots

Add screenshots of the Power BI report and Excel dashboard after creating them locally.
