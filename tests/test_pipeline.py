import pandas as pd
import pytest

from src.data_cleaning import clean_dataset


def write_source(path, omit_day=None):
    dates = pd.date_range("2020-03-14", periods=8)
    confirmed = [0, 20, 30, -2, 50, 60, 70, 80]
    recovered = [0, 5, 10, 15, 20, 25, 30, 35]
    deceased = [0, 1, 1, 0, 2, 2, 3, 3]
    source_rows = []
    for index, date in enumerate(dates):
        if index == omit_day:
            continue
        for status, values in (
            ("Confirmed", confirmed),
            ("Recovered", recovered),
            ("Deceased", deceased),
        ):
            source_rows.append(
                {
                    "Date": date.strftime("%d-%b-%y"),
                    "Date_YMD": date.strftime("%Y-%m-%d"),
                    "Status": status,
                    "TT": values[index],
                    "MH": values[index] if status == "Confirmed" else 0,
                }
            )
    pd.DataFrame(source_rows).to_csv(path, index=False)
    return source_rows


def test_cleaning_preserves_corrections_and_calculates_metrics(tmp_path):
    raw_path = tmp_path / "source.csv"
    clean_path = tmp_path / "clean.csv"
    quality_path = tmp_path / "quality.csv"
    write_source(raw_path)

    clean = clean_dataset(raw_path, clean_path, quality_path)
    india = clean.loc[clean["Region_Code"] == "TT"].sort_values("Date")

    assert india.iloc[3]["Daily_Confirmed"] == -2
    assert india.iloc[3]["Cumulative_Confirmed"] == 48
    assert pd.isna(india.iloc[0]["Recovery_Rate_Pct"])
    assert india.iloc[6]["Seven_Day_Avg_Confirmed"] == pytest.approx(228 / 7)
    assert india.iloc[7]["Recovery_Rate_Pct"] == pytest.approx(140 / 308 * 100)
    assert clean_path.exists()
    assert quality_path.exists()
    assert "negative_reporting_corrections" in pd.read_csv(quality_path)["check"].tolist()


def test_cleaning_rejects_missing_calendar_day_and_logs_it(tmp_path):
    raw_path = tmp_path / "source.csv"
    quality_path = tmp_path / "quality.csv"
    write_source(raw_path, omit_day=3)

    with pytest.raises(ValueError, match="missing calendar dates"):
        clean_dataset(raw_path, tmp_path / "clean.csv", quality_path)

    quality = pd.read_csv(quality_path)
    assert "missing_calendar_dates" in quality["check"].tolist()


def test_cleaning_removes_exact_duplicate_source_rows_and_logs_them(tmp_path):
    raw_path = tmp_path / "source.csv"
    rows = write_source(raw_path)
    pd.DataFrame(rows + [rows[0]]).to_csv(raw_path, index=False)
    quality_path = tmp_path / "quality.csv"

    clean = clean_dataset(raw_path, tmp_path / "clean.csv", quality_path)
    assert not clean.duplicated(["Region_Code", "Date"]).any()
    assert "duplicate_exact_source_rows" in pd.read_csv(quality_path)["check"].tolist()


def test_cleaning_rejects_conflicting_duplicate_date_status_rows(tmp_path):
    raw_path = tmp_path / "source.csv"
    rows = write_source(raw_path)
    conflicting_row = rows[0].copy()
    conflicting_row["TT"] = 17
    pd.DataFrame(rows + [conflicting_row]).to_csv(raw_path, index=False)
    quality_path = tmp_path / "quality.csv"

    with pytest.raises(ValueError, match="duplicate date/status"):
        clean_dataset(raw_path, tmp_path / "clean.csv", quality_path)
