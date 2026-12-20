from pathlib import Path

import pandas as pd
import pytest

from app.connectors.csv_loader import (
    COLUMN_MAP,
    DEFAULT_CSV_PATH,
    SCHEMA,
    load_google_ads_csv,
)

SAMPLE_CSV = DEFAULT_CSV_PATH


def _parse_numeric_cell(value: object) -> float:
    text = str(value).strip()
    if text in {"", "--", "—"}:
        return 0.0
    return float(text.replace(",", ""))


def _read_raw_sample() -> pd.DataFrame:
    return pd.read_csv(
        SAMPLE_CSV,
        skiprows=2,
        encoding="utf-8-sig",
        dtype=str,
        keep_default_na=False,
    )


def test_load_returns_standard_schema():
    df = load_google_ads_csv(SAMPLE_CSV)
    assert list(df.columns) == SCHEMA
    assert (df["platform"] == "google").all()
    assert pd.api.types.is_datetime64_any_dtype(df["date"])


def test_row_count_and_totals_match_file():
    raw = _read_raw_sample()
    is_total = raw.iloc[:, 0].astype(str).str.strip().str.lower().eq("total")
    data_rows = raw.loc[~is_total]
    total_row = raw.loc[is_total].iloc[0]

    df = load_google_ads_csv(SAMPLE_CSV)

    assert len(df) == len(data_rows)
    assert df["impressions"].sum() == pytest.approx(_parse_numeric_cell(total_row["Impr."]))
    assert df["clicks"].sum() == pytest.approx(_parse_numeric_cell(total_row["Clicks"]))
    assert df["spend"].sum() == pytest.approx(_parse_numeric_cell(total_row["Cost"]))
    assert df["conversions"].sum() == pytest.approx(
        _parse_numeric_cell(total_row["Conversions"])
    )
    assert df["conversion_value"].sum() == pytest.approx(
        _parse_numeric_cell(total_row["Conv. value"])
    )


def test_total_row_is_dropped():
    df = load_google_ads_csv(SAMPLE_CSV)
    campaign_names = df["campaign_name"].str.lower()
    assert "total" not in campaign_names.values
    assert not df["campaign_id"].str.lower().eq("--").any()


def test_double_dash_is_zero_and_thousands_are_stripped(tmp_path: Path):
    csv_path = tmp_path / "ads.csv"
    csv_path.write_text(
        "\n".join(
            [
                "Campaign report",
                "All time",
                "Day,Campaign ID,Campaign,Impr.,Clicks,Cost,Conversions,Conv. value",
                '2025-11-03,1003,Display,"1,000",--,12.50,--,--',
                "Total,--,--,1000,0,12.50,0,0",
                "",
            ]
        ),
        encoding="utf-8",
    )

    df = load_google_ads_csv(csv_path)

    assert len(df) == 1
    assert df.loc[0, "impressions"] == 1000
    assert df.loc[0, "clicks"] == 0
    assert df.loc[0, "spend"] == pytest.approx(12.50)
    assert df.loc[0, "conversions"] == pytest.approx(0.0)
    assert df.loc[0, "conversion_value"] == pytest.approx(0.0)


def test_column_map_covers_google_ads_headers():
    assert COLUMN_MAP["Impr."] == "impressions"
    assert COLUMN_MAP["Cost"] == "spend"
    assert COLUMN_MAP["Conv. value"] == "conversion_value"
    assert set(COLUMN_MAP.values()) == set(SCHEMA) - {"platform"}
