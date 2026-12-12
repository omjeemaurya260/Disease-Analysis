"""Download the archived COVID19-India state-wise daily dataset."""

from __future__ import annotations

import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SOURCE_URL = "https://data.covid19india.org/csv/latest/state_wise_daily.csv"
RAW_FILE = PROJECT_ROOT / "data" / "raw" / "state_wise_daily.csv"
REQUIRED_COLUMNS = {"Date_YMD", "Status", "TT"}


def download_dataset(
    url: str = SOURCE_URL, output_path: Path = RAW_FILE
) -> Path:
    """Download and validate the source CSV, then record its provenance."""
    request = Request(url, headers={"User-Agent": "DiseaseTrendAnalysis/1.0"})
    try:
        with urlopen(request, timeout=60) as response:
            content = response.read()
    except (URLError, TimeoutError) as exc:
        raise RuntimeError(f"Could not download COVID-19 dataset from {url}: {exc}") from exc

    text = content.decode("utf-8-sig")
    reader = csv.DictReader(text.splitlines())
    columns = set(reader.fieldnames or [])
    missing_columns = REQUIRED_COLUMNS - columns
    if missing_columns:
        raise ValueError(f"Dataset is missing required columns: {sorted(missing_columns)}")

    rows = list(reader)
    if not rows:
        raise ValueError("Downloaded dataset contains no data rows.")

    dates = [row["Date_YMD"] for row in rows if row.get("Date_YMD")]
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(content)

    metadata = {
        "source_url": url,
        "license": "Creative Commons Attribution 4.0 International (CC BY 4.0)",
        "license_url": "https://github.com/covid19india/data/blob/main/LICENSE_DATA",
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "sha256": hashlib.sha256(content).hexdigest(),
        "record_count": len(rows),
        "first_date": min(dates),
        "last_date": max(dates),
        "columns": reader.fieldnames,
    }
    metadata_path = output_path.with_name("source_metadata.json")
    metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return output_path


if __name__ == "__main__":
    print(f"Downloaded dataset to {download_dataset()}")
