"""Calculate reproducible KPIs and weekly/monthly aggregations."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CLEAN_FILE = PROJECT_ROOT / "data" / "clean" / "covid_india_state_daily.csv"
REPORT_DIR = PROJECT_ROOT / "reports"


def analyze_dataset(clean_path: Path = CLEAN_FILE, report_dir: Path = REPORT_DIR) -> dict:
    """Create KPI, weekly/monthly summaries, and validation-result files."""
    data = pd.read_csv(clean_path, parse_dates=["Date"])
    india = data.loc[data["Region_Code"] == "TT"].sort_values("Date")
    if india.empty:
        raise ValueError("Cleaned data has no India (TT) aggregate rows.")
 
    latest = india.iloc[-1]
    peak_index = india["Seven_Day_Avg_Confirmed"].idxmax()
    peak = india.loc[peak_index]
    latest_states = data.loc[
        (data["Date"] == latest["Date"]) & ~data["Region_Code"].isin(["TT", "UN"])
    ].sort_values("Cumulative_Confirmed", ascending=False)
    valid_recovery_regions = latest_states.loc[
        latest_states["Recovery_Rate_Pct"].between(0, 100, inclusive="both")
    ].sort_values("Recovery_Rate_Pct", ascending=False)
    valid_fatality_regions = latest_states.loc[
        latest_states["Case_Fatality_Rate_Pct"].between(0, 100, inclusive="both")
    ].sort_values("Case_Fatality_Rate_Pct", ascending=False)
    invalid_recovery_rate = latest_states["Recovery_Rate_Pct"].notna() & ~latest_states[
        "Recovery_Rate_Pct"
    ].between(0, 100, inclusive="both")
    invalid_fatality_rate = latest_states["Case_Fatality_Rate_Pct"].notna() & ~latest_states[
        "Case_Fatality_Rate_Pct"
    ].between(0, 100, inclusive="both")
    rate_anomalies = latest_states.loc[invalid_recovery_rate | invalid_fatality_rate]

    report_dir.mkdir(parents=True, exist_ok=True)
    weekly = india.assign(
        ISO_Year=india["Date"].dt.isocalendar().year.astype(int),
        ISO_Week=india["Date"].dt.isocalendar().week.astype(int),
    )
    weekly = (
        weekly.groupby(["ISO_Year", "ISO_Week"], as_index=False)
        .agg(
            New_Confirmed=("Daily_Confirmed", "sum"),
            New_Recovered=("Daily_Recovered", "sum"),
            New_Deaths=("Daily_Deaths", "sum"),
        )
    )
    weekly.to_csv(report_dir / "weekly_trends.csv", index=False)

    monthly = india.assign(Month=india["Date"].dt.to_period("M").astype(str))
    monthly = (
        monthly.groupby("Month", as_index=False)
        .agg(
            New_Confirmed=("Daily_Confirmed", "sum"),
            New_Recovered=("Daily_Recovered", "sum"),
            New_Deaths=("Daily_Deaths", "sum"),
        )
    )
    monthly.to_csv(report_dir / "monthly_trends.csv", index=False)

    kpis = {
        "data_source": "COVID19-India state_wise_daily.csv",
        "coverage_start": india["Date"].min().date().isoformat(),
        "coverage_end": latest["Date"].date().isoformat(),
        "national_totals_from_daily_reports": {
            "confirmed": int(latest["Cumulative_Confirmed"]),
            "recovered": int(latest["Cumulative_Recovered"]),
            "deaths": int(latest["Cumulative_Deaths"]),
        },
        "latest_day": {
            "date": latest["Date"].date().isoformat(),
            "new_confirmed": int(latest["Daily_Confirmed"]),
            "new_recovered": int(latest["Daily_Recovered"]),
            "new_deaths": int(latest["Daily_Deaths"]),
            "seven_day_average_confirmed": round(float(latest["Seven_Day_Avg_Confirmed"]), 2),
        },
        "peak_seven_day_average": {
            "date": peak["Date"].date().isoformat(),
            "value": round(float(peak["Seven_Day_Avg_Confirmed"]), 2),
        },
        "latest_recovery_rate_pct": round(float(latest["Recovery_Rate_Pct"]), 4),
        "latest_case_fatality_rate_pct": round(float(latest["Case_Fatality_Rate_Pct"]), 4),
        "highest_valid_region_recovery_rate": (
            {
                "region": valid_recovery_regions.iloc[0]["Region"],
                "rate_pct": round(float(valid_recovery_regions.iloc[0]["Recovery_Rate_Pct"]), 4),
            }
            if not valid_recovery_regions.empty
            else None
        ),
        "highest_valid_region_case_fatality_rate": (
            {
                "region": valid_fatality_regions.iloc[0]["Region"],
                "rate_pct": round(float(valid_fatality_regions.iloc[0]["Case_Fatality_Rate_Pct"]), 4),
            }
            if not valid_fatality_regions.empty
            else None
        ),
        "latest_region_rate_anomalies": [
            {
                "region": row.Region,
                "recovery_rate_pct": (
                    round(float(row.Recovery_Rate_Pct), 4)
                    if pd.notna(row.Recovery_Rate_Pct)
                    else None
                ),
                "case_fatality_rate_pct": (
                    round(float(row.Case_Fatality_Rate_Pct), 4)
                    if pd.notna(row.Case_Fatality_Rate_Pct)
                    else None
                ),
            }
            for row in rate_anomalies.itertuples()
        ],
        "top_regions_by_cumulative_confirmed": [
            {
                "region": row.Region,
                "confirmed": int(row.Cumulative_Confirmed),
                "deaths": int(row.Cumulative_Deaths),
                "recovery_rate_pct": (
                    round(float(row.Recovery_Rate_Pct), 4)
                    if pd.notna(row.Recovery_Rate_Pct)
                    else None
                ),
                "case_fatality_rate_pct": (
                    round(float(row.Case_Fatality_Rate_Pct), 4)
                    if pd.notna(row.Case_Fatality_Rate_Pct)
                    else None
                ),
            }
            for row in latest_states.head(10).itertuples()
        ],
        "interpretation_note": (
            "Cumulative totals are sums of the daily reports in this dataset's coverage window. "
            "They may differ slightly from separately published cumulative snapshots."
        ),
    }
    (report_dir / "kpis.json").write_text(json.dumps(kpis, indent=2), encoding="utf-8")

    expected_average = india["Daily_Confirmed"].rolling(window=7, min_periods=7).mean()
    averages_match = np.allclose(
        india["Seven_Day_Avg_Confirmed"].iloc[6:].to_numpy(),
        expected_average.iloc[6:].to_numpy(),
    )
    regional = data.loc[data["Region_Code"] != "TT"]
    regional_totals = regional.groupby("Date")[
        ["Daily_Confirmed", "Daily_Recovered", "Daily_Deaths"]
    ].sum()
    india_daily = india.set_index("Date")[
        ["Daily_Confirmed", "Daily_Recovered", "Daily_Deaths"]
    ]
    mismatch_dates = int(
        (regional_totals.round() != india_daily.loc[regional_totals.index].round())
        .any(axis=1)
        .sum()
    )
    duplicate_free = not data.duplicated(["Region_Code", "Date"]).any()
    checks = [
        ("India daily records exist", "PASS" if not india.empty else "FAIL", f"{len(india)} national records"),
        (
            "No duplicate region/date records",
            "PASS" if duplicate_free else "FAIL",
            "Key: Region_Code + Date",
        ),
        (
            "Seven-day average matches rolling calculation",
            "PASS" if averages_match else "FAIL",
            "First six values are blank by definition",
        ),
        (
            "Regional daily totals reconcile with India",
            "PASS" if mismatch_dates == 0 else "WARNING",
            f"{mismatch_dates} date(s) differ; source India aggregate is retained",
        ),
        (
            "Negative daily corrections retained",
            "PASS",
            f"{int((data['Daily_Confirmed'] < 0).sum() + (data['Daily_Recovered'] < 0).sum() + (data['Daily_Deaths'] < 0).sum())} negative records",
        ),
    ]
    pd.DataFrame(
        [
            {"check": name, "result": result, "details": details}
            for name, result, details in checks
        ]
    ).to_csv(report_dir / "test_results.csv", index=False)
    return kpis


if __name__ == "__main__":
    result = analyze_dataset()
    print(json.dumps(result, indent=2))
