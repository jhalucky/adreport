"""Pure metric functions over the standard ad-performance schema."""

from __future__ import annotations

from typing import Any

import pandas as pd

RAW_COLUMNS = [
    "impressions",
    "clicks",
    "spend",
    "conversions",
    "conversion_value",
]

DERIVED_COLUMNS = ["ctr", "cpc", "cpa", "conversion_rate", "roas"]

SUMMARY_KEYS = RAW_COLUMNS + DERIVED_COLUMNS

CAMPAIGN_KEYS = ["campaign_id", "campaign_name"]


def filter_month(df: pd.DataFrame, year: int, month: int) -> pd.DataFrame:
    """Return rows whose date falls in the given calendar month."""
    dates = pd.to_datetime(df["date"])
    mask = (dates.dt.year == year) & (dates.dt.month == month)
    return df.loc[mask].copy().reset_index(drop=True)


def summarize(df: pd.DataFrame) -> dict[str, float | int | None]:
    """Sum raw columns, then compute ratios. Division by zero returns None."""
    totals = _sum_raw(df)
    return {**totals, **_derived_metrics(totals)}


def by_campaign(df: pd.DataFrame) -> pd.DataFrame:
    """Same metrics as summarize, one row per campaign."""
    if df.empty:
        return pd.DataFrame(columns=CAMPAIGN_KEYS + SUMMARY_KEYS)

    grouped = (
        df.groupby(CAMPAIGN_KEYS, as_index=False, sort=True)[RAW_COLUMNS]
        .sum()
    )
    derived_rows = [
        _derived_metrics(row)
        for row in grouped[RAW_COLUMNS].to_dict(orient="records")
    ]
    derived = pd.DataFrame(derived_rows, index=grouped.index, dtype=object)
    return pd.concat([grouped, derived], axis=1)[CAMPAIGN_KEYS + SUMMARY_KEYS]


def month_over_month(
    current: dict[str, Any],
    previous: dict[str, Any],
) -> dict[str, dict[str, float | int | None]]:
    """Absolute and percent change between two summarize() dicts.

    Percent change is (current - previous) / previous. Safe division returns
    None when the previous value is 0 or either value is None.
    """
    absolute: dict[str, float | int | None] = {}
    percent: dict[str, float | int | None] = {}
    for key in current:
        cur = current[key]
        prev = previous.get(key)
        if cur is None or prev is None:
            absolute[key] = None
            percent[key] = None
            continue
        delta = cur - prev
        absolute[key] = delta
        percent[key] = _safe_div(delta, prev)
    return {"absolute": absolute, "percent": percent}


def top_bottom_campaigns(
    df: pd.DataFrame,
    metric: str,
    n: int = 3,
) -> dict[str, pd.DataFrame]:
    """Return the top and bottom n campaigns by metric."""
    if metric not in SUMMARY_KEYS:
        raise ValueError(f"Unknown metric {metric!r}. Expected one of {SUMMARY_KEYS}")

    campaigns = by_campaign(df)
    ranked = campaigns.dropna(subset=[metric])
    top = (
        ranked.sort_values(metric, ascending=False, kind="mergesort")
        .head(n)
        .reset_index(drop=True)
    )
    bottom = (
        ranked.sort_values(metric, ascending=True, kind="mergesort")
        .head(n)
        .reset_index(drop=True)
    )
    return {"top": top, "bottom": bottom}


def _sum_raw(df: pd.DataFrame) -> dict[str, float | int]:
    impressions = int(df["impressions"].sum()) if len(df) else 0
    clicks = int(df["clicks"].sum()) if len(df) else 0
    return {
        "impressions": impressions,
        "clicks": clicks,
        "spend": float(df["spend"].sum()) if len(df) else 0.0,
        "conversions": float(df["conversions"].sum()) if len(df) else 0.0,
        "conversion_value": float(df["conversion_value"].sum()) if len(df) else 0.0,
    }


def _derived_metrics(totals: dict[str, float | int]) -> dict[str, float | None]:
    impressions = totals["impressions"]
    clicks = totals["clicks"]
    spend = totals["spend"]
    conversions = totals["conversions"]
    conversion_value = totals["conversion_value"]
    return {
        "ctr": _safe_div(clicks, impressions),
        "cpc": _safe_div(spend, clicks),
        "cpa": _safe_div(spend, conversions),
        "conversion_rate": _safe_div(conversions, clicks),
        "roas": _safe_div(conversion_value, spend),
    }


def _safe_div(numerator: float | int | None, denominator: float | int | None) -> float | None:
    if numerator is None or denominator is None:
        return None
    if denominator == 0:
        return None
    return numerator / denominator
