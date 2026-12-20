"""Flag sharp campaign CPA and lead changes. Account-level card metrics are omitted."""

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
MAX_HIGHLIGHTS = 5
MIN_SPEND_SHARE = 0.05
MIN_LEADS = 10
ACCOUNT_CARD_METRICS = ("cpa", "conversions", "conversion_rate")


def find_highlights(
    current: pd.DataFrame,
    previous: pd.DataFrame,
    threshold: float = METRIC_MOVE_THRESHOLD,
) -> dict[str, list[dict]]:
    """Return campaign-level highlights only (no summary-card account metrics)."""
    return {
        "account": [],
        "campaigns": campaign_highlights(current, previous, threshold),
    }


def account_highlights(
    current: pd.DataFrame,
    previous: pd.DataFrame,
    threshold: float = METRIC_MOVE_THRESHOLD,
) -> list[dict]:
    """Flag account metrics that moved more than threshold, excluding card metrics."""
    current_summary = summarize(current)
    previous_summary = summarize(previous)
    mom = month_over_month(current_summary, previous_summary)
    highlights = []
    for metric in current_summary:
        if metric in ACCOUNT_CARD_METRICS:
            continue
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
    """Flag large campaigns whose CPA or leads changed by more than threshold."""
    current_campaigns = by_campaign(current)
    previous_campaigns = by_campaign(previous)
    if current_campaigns.empty or previous_campaigns.empty:
        return []

    total_spend = float(current_campaigns["spend"].sum())
    previous_by_id = previous_campaigns.set_index("campaign_id")
    highlights = []
    for row in current_campaigns.to_dict(orient="records"):
        campaign_id = row["campaign_id"]
        if campaign_id not in previous_by_id.index:
            continue
        previous_row = previous_by_id.loc[campaign_id]
        if not _is_large_enough(row, previous_row, total_spend):
            continue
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
    return _sort_by_magnitude(highlights)[:MAX_HIGHLIGHTS]


def _is_large_enough(row: dict, previous_row, total_spend: float) -> bool:
    current_leads = row.get("conversions") or 0
    previous_leads = previous_row["conversions"] or 0
    if current_leads < MIN_LEADS or previous_leads < MIN_LEADS:
        return False
    if total_spend <= 0:
        return False
    spend = row.get("spend") or 0
    return (spend / total_spend) >= MIN_SPEND_SHARE


def _moved_more_than(percent: float | None, threshold: float) -> bool:
    if percent is None:
        return False
    return abs(percent) > threshold


def _sort_by_magnitude(highlights: list[dict]) -> list[dict]:
    return sorted(highlights, key=lambda item: abs(item["percent"]), reverse=True)
