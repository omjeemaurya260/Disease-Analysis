"""Generate presentation-ready charts from the cleaned daily dataset."""

from __future__ import annotations
 
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CLEAN_FILE = PROJECT_ROOT / "data" / "clean" / "covid_india_state_daily.csv"
CHART_DIR = PROJECT_ROOT / "reports" / "charts"


def create_charts(clean_path: Path = CLEAN_FILE, chart_dir: Path = CHART_DIR) -> list[Path]:
    """Create seven national and region-comparison charts."""
    data = pd.read_csv(clean_path, parse_dates=["Date"])
    india = data.loc[data["Region_Code"] == "TT"].sort_values("Date")
    latest_date = india["Date"].max()
    regions = data.loc[
        (data["Date"] == latest_date) & ~data["Region_Code"].isin(["TT", "UN"])
    ].copy()
    chart_dir.mkdir(parents=True, exist_ok=True)
    outputs: list[Path] = []

    def save(name: str) -> None:
        path = chart_dir / name
        plt.tight_layout()
        plt.savefig(path, dpi=160, bbox_inches="tight")
        plt.close()
        outputs.append(path)

    plt.figure(figsize=(12, 5))
    plt.plot(india["Date"], india["Daily_Confirmed"], color="#9b2226", linewidth=1)
    plt.title("India: Daily Reported COVID-19 Cases")
    plt.xlabel("Date")
    plt.ylabel("Daily confirmed cases")
    plt.gca().xaxis.set_major_locator(mdates.MonthLocator(interval=2))
    plt.gca().xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    plt.xticks(rotation=35)
    save("daily_confirmed_cases.png")

    plt.figure(figsize=(12, 5))
    plt.plot(
        india["Date"],
        india["Seven_Day_Avg_Confirmed"],
        color="#005f73",
        linewidth=2,
    )
    plt.title("India: Seven-Day Average of Daily Reported Cases")
    plt.xlabel("Date")
    plt.ylabel("7-day average cases")
    plt.gca().xaxis.set_major_locator(mdates.MonthLocator(interval=2))
    plt.gca().xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    plt.xticks(rotation=35)
    save("seven_day_average.png")

    for metric, title, filename, color in (
        ("Cumulative_Confirmed", "Regions with Highest Cumulative Confirmed Cases", "region_confirmed_cases.png", "#0a9396"),
        ("Cumulative_Deaths", "Regions with Highest Cumulative Deaths", "region_deaths.png", "#ae2012"),
    ):
        top = regions.nlargest(10, metric).sort_values(metric)
        plt.figure(figsize=(10, 6))
        plt.barh(top["Region"], top[metric], color=color)
        plt.title(f"{title} (as of {latest_date.date()})")
        plt.xlabel("Reported people")
        plt.ylabel("State / union territory")
        save(filename)

    monthly = india.assign(Month=india["Date"].dt.to_period("M").astype(str)).groupby("Month")[
        ["Daily_Confirmed", "Daily_Recovered", "Daily_Deaths"]
    ].sum()
    plt.figure(figsize=(12, 5))
    plt.plot(monthly.index, monthly["Daily_Confirmed"], marker="o", label="Confirmed")
    plt.plot(monthly.index, monthly["Daily_Recovered"], marker="o", label="Recovered")
    plt.title("India: Monthly Reported COVID-19 Trends")
    plt.xlabel("Month")
    plt.ylabel("Reported daily totals")
    plt.xticks(rotation=45)
    plt.legend()
    save("monthly_trends.png")

    for metric, title, filename, color in (
        ("Recovery_Rate_Pct", "Regions with Highest Reported Recovery Rate", "region_recovery_rate.png", "#2a9d8f"),
        ("Case_Fatality_Rate_Pct", "Regions with Highest Reported Case Fatality Rate", "region_case_fatality_rate.png", "#e76f51"),
    ):
        top = regions.nlargest(10, metric).sort_values(metric)
        plt.figure(figsize=(10, 6))
        plt.barh(top["Region"], top[metric], color=color)
        plt.title(f"{title} (as of {latest_date.date()})")
        plt.xlabel("Rate (%)")
        plt.ylabel("State / union territory")
        save(filename)

    return outputs


if __name__ == "__main__":
    for chart in create_charts():
        print(f"Created {chart}")
