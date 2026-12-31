"""Validate, reshape, and enrich COVID19-India daily observations."""

from __future__ import annotations
 
import logging
from pathlib import Path

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_FILE = PROJECT_ROOT / "data" / "raw" / "state_wise_daily.csv"
CLEAN_FILE = PROJECT_ROOT / "data" / "clean" / "covid_india_state_daily.csv"
QUALITY_FILE = PROJECT_ROOT / "reports" / "data_quality_log.csv"

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
LOGGER = logging.getLogger(__name__)

REGION_NAMES = {
    "AN": "Andaman and Nicobar Islands",
    "AP": "Andhra Pradesh",
    "AR": "Arunachal Pradesh",
    "AS": "Assam",
    "BR": "Bihar",
    "CH": "Chandigarh",
    "CT": "Chhattisgarh",
    "DD": "Daman and Diu (legacy series)",
    "DN": "Dadra and Nagar Haveli and Daman and Diu",
    "DL": "Delhi",
    "GA": "Goa",
    "GJ": "Gujarat",
    "HR": "Haryana",
    "HP": "Himachal Pradesh",
    "JK": "Jammu and Kashmir",
    "JH": "Jharkhand",
    "KA": "Karnataka",
    "KL": "Kerala",
    "LA": "Ladakh",
    "LD": "Lakshadweep",
    "MP": "Madhya Pradesh",
    "MH": "Maharashtra",
    "MN": "Manipur",
    "ML": "Meghalaya",
    "MZ": "Mizoram",
    "NL": "Nagaland",
    "OR": "Odisha",
    "PY": "Puducherry",
    "PB": "Punjab",
    "RJ": "Rajasthan",
    "SK": "Sikkim",
    "TN": "Tamil Nadu",
    "TG": "Telangana",
    "TR": "Tripura",
    "UP": "Uttar Pradesh",
    "UT": "Uttarakhand",
    "WB": "West Bengal",
    "UN": "Unassigned",
    "TT": "India",
}
STATUS_TO_METRIC = {
    "Confirmed": "Daily_Confirmed",
    "Recovered": "Daily_Recovered",
    "Deceased": "Daily_Deaths",
}
METRICS = list(STATUS_TO_METRIC.values())
REQUIRED_SOURCE_COLUMNS = {"Date_YMD", "Status"}


def clean_dataset(
    raw_path: Path = RAW_FILE,
    output_path: Path = CLEAN_FILE,
    quality_path: Path = QUALITY_FILE,
) -> pd.DataFrame:
    """Return a state/date fact table and write it and its quality log to disk."""
    raw = pd.read_csv(raw_path, dtype={"Date_YMD": "string", "Status": "string"})
    missing_columns = REQUIRED_SOURCE_COLUMNS - set(raw.columns)
    if missing_columns:
        raise ValueError(f"Source CSV is missing columns: {sorted(missing_columns)}")

    value_columns = [column for column in raw.columns if column not in {"Date", "Date_YMD", "Status"}]
    unknown_codes = sorted(set(value_columns) - REGION_NAMES.keys())
    if unknown_codes:
        raise ValueError(f"Source contains unmapped region codes: {unknown_codes}")

    quality: list[dict[str, object]] = []

    def record(check: str, affected_rows: int, details: str, severity: str = "INFO") -> None:
        quality.append(
            {
                "check": check,
                "severity": severity,
                "affected_rows": affected_rows,
                "details": details,
            }
        )

    invalid_dates = pd.to_datetime(raw["Date_YMD"], errors="coerce").isna()
    if invalid_dates.any():
        record("invalid_dates", int(invalid_dates.sum()), "Rows with invalid dates were rejected.", "ERROR")
        quality_path.parent.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(quality).to_csv(quality_path, index=False)
        raise ValueError("Source contains invalid dates; see data_quality_log.csv.")

    unexpected_statuses = sorted(set(raw["Status"].dropna()) - STATUS_TO_METRIC.keys())
    missing_status_rows = int(raw["Status"].isna().sum())
    if unexpected_statuses or missing_status_rows:
        details = f"Unexpected statuses={unexpected_statuses}; blank statuses={missing_status_rows}."
        record("invalid_status", missing_status_rows + len(unexpected_statuses), details, "ERROR")
        quality_path.parent.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(quality).to_csv(quality_path, index=False)
        raise ValueError(f"Source contains unsupported statuses: {details}")

    exact_duplicates = int(raw.duplicated().sum())
    if exact_duplicates:
        record(
            "duplicate_exact_source_rows",
            exact_duplicates,
            "Exact duplicate source rows were removed after being counted.",
            "WARNING",
        )
        raw = raw.drop_duplicates().copy()

    duplicate_rows = int(raw.duplicated(["Date_YMD", "Status"]).sum())
    if duplicate_rows:
        record("duplicate_date_status", duplicate_rows, "Duplicate source date/status records were rejected.", "ERROR")
        quality_path.parent.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(quality).to_csv(quality_path, index=False)
        raise ValueError("Source contains duplicate date/status records.")

    long = raw.melt(
        id_vars=["Date_YMD", "Status"],
        value_vars=value_columns,
        var_name="Region_Code",
        value_name="Count",
    )
    long["Count"] = pd.to_numeric(long["Count"], errors="coerce")
    invalid_counts = int(long["Count"].isna().sum())
    if invalid_counts:
        record(
            "missing_or_invalid_daily_values",
            invalid_counts,
            "Blank or non-numeric daily values were set to zero; review source before reuse.",
            "WARNING",
        )
        long["Count"] = long["Count"].fillna(0)

    duplicate_facts = int(long.duplicated(["Date_YMD", "Status", "Region_Code"]).sum())
    if duplicate_facts:
        record("duplicate_region_facts", duplicate_facts, "Duplicate region/date/status facts were rejected.", "ERROR")
        quality_path.parent.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(quality).to_csv(quality_path, index=False)
        raise ValueError("Source contains duplicate region/date/status facts.")

    negative_values = int((long["Count"] < 0).sum())
    if negative_values:
        record(
            "negative_reporting_corrections",
            negative_values,
            "Negative daily corrections are retained as reported; do not clamp them to zero.",
            "WARNING",
        )

    daily = (
        long.pivot(index=["Date_YMD", "Region_Code"], columns="Status", values="Count")
        .rename(columns=STATUS_TO_METRIC)
        .reset_index()
    )
    missing_metrics = sorted(set(METRICS) - set(daily.columns))
    if missing_metrics:
        raise ValueError(f"Source is missing required measures: {missing_metrics}")

    for metric in METRICS:
        if daily[metric].isna().any():
            missing = int(daily[metric].isna().sum())
            record(
                f"missing_{metric.lower()}",
                missing,
                "Missing metric values were set to zero; review source before reuse.",
                "WARNING",
            )
            daily[metric] = daily[metric].fillna(0)

    dates = pd.to_datetime(daily["Date_YMD"], format="%Y-%m-%d")
    calendar = pd.date_range(dates.min(), dates.max(), freq="D")
    missing_dates = int(len(calendar.difference(pd.DatetimeIndex(dates.unique()))))
    if missing_dates:
        record(
            "missing_calendar_dates",
            missing_dates,
            "The source has date gaps; seven-day averages must not be interpreted until reviewed.",
            "ERROR",
        )
        quality_path.parent.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(quality).to_csv(quality_path, index=False)
        raise ValueError("Source has missing calendar dates; see data_quality_log.csv.")

    daily["Date"] = dates
    daily["Region"] = daily["Region_Code"].map(REGION_NAMES)
    daily["Country"] = "India"
    daily["Region_Type"] = np.select(
        [daily["Region_Code"].eq("TT"), daily["Region_Code"].eq("UN")],
        ["COUNTRY", "OTHER"],
        default="STATE_UT",
    )
    daily = daily.sort_values(["Region_Code", "Date"]).reset_index(drop=True)

    for metric, cumulative_metric in (
        ("Daily_Confirmed", "Cumulative_Confirmed"),
        ("Daily_Recovered", "Cumulative_Recovered"),
        ("Daily_Deaths", "Cumulative_Deaths"),
    ):
        daily[cumulative_metric] = daily.groupby("Region_Code", sort=False)[metric].cumsum()

    daily["Seven_Day_Avg_Confirmed"] = daily.groupby("Region_Code", sort=False)[
        "Daily_Confirmed"
    ].transform(lambda values: values.rolling(window=7, min_periods=7).mean())
    daily["Recovery_Rate_Pct"] = (
        daily["Cumulative_Recovered"]
        .div(daily["Cumulative_Confirmed"].where(daily["Cumulative_Confirmed"] != 0))
        .mul(100)
    )
    daily["Case_Fatality_Rate_Pct"] = (
        daily["Cumulative_Deaths"]
        .div(daily["Cumulative_Confirmed"].where(daily["Cumulative_Confirmed"] != 0))
        .mul(100)
    )
    recovery_anomalies = int(
        (~daily["Recovery_Rate_Pct"].between(0, 100, inclusive="both"))
        .where(daily["Recovery_Rate_Pct"].notna(), False)
        .sum()
    )
    fatality_anomalies = int(
        (~daily["Case_Fatality_Rate_Pct"].between(0, 100, inclusive="both"))
        .where(daily["Case_Fatality_Rate_Pct"].notna(), False)
        .sum()
    )
    if recovery_anomalies:
        record(
            "recovery_rate_outside_0_100_pct",
            recovery_anomalies,
            "Source-derived ratios outside 0-100% are retained and flagged, not clipped.",
            "WARNING",
        )
    if fatality_anomalies:
        record(
            "case_fatality_rate_outside_0_100_pct",
            fatality_anomalies,
            "Source-derived ratios outside 0-100% are retained and flagged, not clipped.",
            "WARNING",
        )
    negative_cumulative = sum(int((daily[column] < 0).sum()) for column in (
        "Cumulative_Confirmed",
        "Cumulative_Recovered",
        "Cumulative_Deaths",
    ))
    if negative_cumulative:
        record(
            "negative_cumulative_totals",
            negative_cumulative,
            "Negative cumulative totals are retained and flagged for source review.",
            "ERROR",
        )
    daily = daily[
        [
            "Date",
            "Country",
            "Region",
            "Region_Code",
            "Region_Type",
            "Daily_Confirmed",
            "Daily_Recovered",
            "Daily_Deaths",
            "Cumulative_Confirmed",
            "Cumulative_Recovered",
            "Cumulative_Deaths",
            "Seven_Day_Avg_Confirmed",
            "Recovery_Rate_Pct",
            "Case_Fatality_Rate_Pct",
        ]
    ]

    india = daily[daily["Region_Code"] == "TT"].set_index("Date")
    reported_regions = daily[daily["Region_Code"] != "TT"]
    region_totals = reported_regions.groupby("Date")[METRICS].sum()
    total_mismatches = int(
        (
            region_totals[METRICS].round().values
            != india.loc[region_totals.index, METRICS].round().values
        )
        .any(axis=1)
        .sum()
    )
    record(
        "india_vs_state_daily_totals",
        total_mismatches,
        "Dates where summed regional values (including unassigned) differ from India; source totals are retained.",
        "WARNING" if total_mismatches else "INFO",
    )
    record(
        "source_rows_processed",
        len(raw),
        f"Processed {len(raw)} source rows across {daily['Region_Code'].nunique()} regions and "
        f"{daily['Date'].nunique()} dates.",
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    quality_path.parent.mkdir(parents=True, exist_ok=True)
    daily.to_csv(output_path, index=False, date_format="%Y-%m-%d")
    pd.DataFrame(quality).to_csv(quality_path, index=False)
    LOGGER.info("Wrote %s rows to %s", len(daily), output_path)
    LOGGER.info("Wrote data quality log to %s", quality_path)
    return daily


if __name__ == "__main__":
    clean_dataset()
