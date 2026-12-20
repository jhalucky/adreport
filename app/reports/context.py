"""Assemble a numbers-only report context from the standard-schema DataFrame."""

from __future__ import annotations

import pandas as pd

from app.metrics.calculations import (
    by_campaign,
    filter_month,
    month_over_month,
    summarize,
    top_bottom_campaigns,
)
from app.metrics.highlights import find_highlights

MIN_LEADS = 10
BEST_WORST_METRIC = "roas"


def build_context(df: pd.DataFrame, year: int, month: int, client_name: str) -> dict:
    current = filter_month(df, year, month)
    previous_year, previous_month = _previous_year_month(year, month)
    previous = filter_month(df, previous_year, previous_month)

    summary = summarize(current)
    previous_summary = summarize(previous)
    campaigns = by_campaign(current)
    qualified = current.loc[
        current["campaign_id"].isin(_campaigns_with_min_leads(campaigns))
    ]
    ranked = top_bottom_campaigns(qualified, BEST_WORST_METRIC)

    return {
        "client": client_name,
        "period": {"year": year, "month": month},
        "summary": summary,
        "previous": previous_summary,
        "changes": month_over_month(summary, previous_summary),
        "best": _records(ranked["top"]),
        "worst": _records(ranked["bottom"]),
        "highlights": find_highlights(current, previous),
        "campaigns": _records(campaigns),
    }


def _previous_year_month(year: int, month: int) -> tuple[int, int]:
    if month == 1:
        return year - 1, 12
    return year, month - 1


def _campaigns_with_min_leads(campaigns: pd.DataFrame) -> pd.Series:
    if campaigns.empty:
        return pd.Series(dtype=object)
    return campaigns.loc[campaigns["conversions"] >= MIN_LEADS, "campaign_id"]


def _records(frame: pd.DataFrame) -> list[dict]:
    if frame.empty:
        return []
    return frame.to_dict(orient="records")
