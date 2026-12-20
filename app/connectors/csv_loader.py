"""Load Google Ads CSV exports into the standard reporting schema."""

from pathlib import Path

import pandas as pd

DEFAULT_CSV_PATH = (
    Path(__file__).resolve().parents[2] / "data" / "samples" / "google_ads_sample.csv"
)

SCHEMA = [
    "date",
    "platform",
    "campaign_id",
    "campaign_name",
    "impressions",
    "clicks",
    "spend",
    "conversions",
    "conversion_value",
]

COLUMN_MAP = {
    "Day": "date",
    "Campaign ID": "campaign_id",
    "Campaign": "campaign_name",
    "Impr.": "impressions",
    "Clicks": "clicks",
    "Cost": "spend",
    "Conversions": "conversions",
    "Conv. value": "conversion_value",
}

NUMERIC_COLUMNS = [
    "impressions",
    "clicks",
    "spend",
    "conversions",
    "conversion_value",
]

INTEGER_COLUMNS = ["impressions", "clicks"]


def load_google_ads_csv(path: str | Path | None = None) -> pd.DataFrame:
    """Read a Google Ads CSV export and return a DataFrame in the standard schema.

    Skips the two title rows above the header, drops the Total row, strips
    thousands separators, treats "--" as 0, and parses dates.
    """
    csv_path = Path(path) if path is not None else DEFAULT_CSV_PATH
    df = pd.read_csv(
        csv_path,
        skiprows=2,
        encoding="utf-8-sig",
        dtype=str,
        keep_default_na=False,
    )
    df = _drop_total_row(df)

    missing = [column for column in COLUMN_MAP if column not in df.columns]
    if missing:
        raise ValueError(f"Missing expected columns: {missing}")

    df = df.rename(columns=COLUMN_MAP)
    df["platform"] = "google"
    df["date"] = pd.to_datetime(df["date"], errors="raise")
    df["campaign_id"] = df["campaign_id"].astype(str).str.strip()
    df["campaign_name"] = df["campaign_name"].astype(str).str.strip()

    for column in NUMERIC_COLUMNS:
        df[column] = _parse_numeric(df[column])
    for column in INTEGER_COLUMNS:
        df[column] = df[column].round().astype(int)

    return df[SCHEMA].reset_index(drop=True)


def _drop_total_row(df: pd.DataFrame) -> pd.DataFrame:
    first_col = df.columns[0]
    is_total = df[first_col].astype(str).str.strip().str.lower().eq("total")
    return df.loc[~is_total].copy()


def _parse_numeric(series: pd.Series) -> pd.Series:
    cleaned = (
        series.astype(str)
        .str.strip()
        .replace({"--": "0", "—": "0", "": "0"})
        .str.replace(",", "", regex=False)
    )
    return pd.to_numeric(cleaned, errors="coerce").fillna(0)
