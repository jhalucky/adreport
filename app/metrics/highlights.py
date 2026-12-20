"""Flag large month-over-month metric moves and sharp campaign CPA/conversion changes."""

from __future__ import annotations

import pandas as pd

from app.metrics.calculations import (
    SUMMARY_KEYS,
    by_campaign,
    month_over_month,
    summarize,
)

METRIC_MOVE_THRESHOLD = 0.15
CAMPAIGN_WATCH_METRICS = ("cpa", "conversions")


def find_highlights(
    current: pd.DataFrame,
    previous: pd.DataFrame,
    threshold: float = METRIC_MOVE_THRESHOLD,
) -> dict[str, list[dict]]:
    """Return account-level and campaign-level highlights for two months of data."""
    return {
        "account": account_highlights(current, previous, threshold),
        "campaigns": campaign_highlights(current, previous, threshold),
    }


def account_highlights(
    current: pd.DataFrame,
    previous: pd.DataFrame,
    threshold: float = METRIC_MOVE_THRESHOLD,
) -> list[dict]:
    """Flag any account metric whose percent change is greater than threshold."""
    current_summary = summarize(current)
    previous_summary = summarize(previous)
    mom = month_over_month(current_summary, previous_summary)
    highlights = []
    for metric in current_summary:
        percent = mom["percent"][metric]
        if not _moved_more_than(percent, threshold):
            continue
        highlights.append(
            {
                "metric": metric,
                "current": current_summary[metric],
                "previous": previous_summary[metric],
                "absolute": mom["absolute"][metric],
                "percent": percent,
            }
        )
    return _sort_by_magnitude(highlights)


def campaign_highlights(
    current: pd.DataFrame,
    previous: pd.DataFrame,
    threshold: float = METRIC_MOVE_THRESHOLD,
) -> list[dict]:
    """Flag campaigns whose CPA or conversions changed by more than threshold."""
    current_campaigns = by_campaign(current)
    previous_campaigns = by_campaign(previous)
    if current_campaigns.empty or previous_campaigns.empty:
        return []

    previous_by_id = previous_campaigns.set_index("campaign_id")
    highlights = []
    for row in current_campaigns.to_dict(orient="records"):
        campaign_id = row["campaign_id"]
        if campaign_id not in previous_by_id.index:
            continue
        previous_row = previous_by_id.loc[campaign_id]
        current_metrics = {key: row[key] for key in SUMMARY_KEYS}
        previous_metrics = {key: previous_row[key] for key in SUMMARY_KEYS}
        mom = month_over_month(current_metrics, previous_metrics)
        for metric in CAMPAIGN_WATCH_METRICS:
            percent = mom["percent"][metric]
            if not _moved_more_than(percent, threshold):
                continue
            highlights.append(
                {
                    "campaign_id": campaign_id,
                    "campaign_name": row["campaign_name"],
                    "metric": metric,
                    "current": current_metrics[metric],
                    "previous": previous_metrics[metric],
                    "absolute": mom["absolute"][metric],
                    "percent": percent,
                }
            )
    return _sort_by_magnitude(highlights)


def _moved_more_than(percent: float | None, threshold: float) -> bool:
    if percent is None:
        return False
    return abs(percent) > threshold


def _sort_by_magnitude(highlights: list[dict]) -> list[dict]:
    return sorted(highlights, key=lambda item: abs(item["percent"]), reverse=True)
