import pandas as pd
import pytest

from app.metrics.highlights import (
    account_highlights,
    campaign_highlights,
    find_highlights,
)


def _row(
    date: str,
    campaign_id: str,
    campaign_name: str,
    impressions: int,
    clicks: int,
    spend: float,
    conversions: float,
    conversion_value: float,
) -> dict:
    return {
        "date": pd.Timestamp(date),
        "platform": "google",
        "campaign_id": campaign_id,
        "campaign_name": campaign_name,
        "impressions": impressions,
        "clicks": clicks,
        "spend": spend,
        "conversions": conversions,
        "conversion_value": conversion_value,
    }


def _months() -> tuple[pd.DataFrame, pd.DataFrame]:
    """October is stable. November plants a Generic - Search conversion collapse.

    Brand stays flat (0% change).
    Generic - Search: conversions 20 → 5 (−75%), CPA 20 → 80 (+300%).
    """
    previous = pd.DataFrame(
        [
            _row("2025-10-01", "1001", "Brand Search", 1000, 100, 200.0, 10.0, 400.0),
            _row("2025-10-01", "1004", "Generic - Search", 2000, 200, 400.0, 20.0, 800.0),
        ]
    )
    current = pd.DataFrame(
        [
            _row("2025-11-01", "1001", "Brand Search", 1000, 100, 200.0, 10.0, 400.0),
            _row("2025-11-01", "1004", "Generic - Search", 2000, 200, 400.0, 5.0, 200.0),
        ]
    )
    return current, previous


def test_account_flags_metrics_moved_more_than_15_percent():
    current, previous = _months()
    flags = account_highlights(current, previous)
    by_metric = {item["metric"]: item for item in flags}

    # Account conversions 30 → 15 (−50%), CPA 20 → 40 (+100%).
    assert by_metric["conversions"]["percent"] == pytest.approx(-0.50)
    assert by_metric["cpa"]["percent"] == pytest.approx(1.0)
    assert by_metric["conversion_value"]["percent"] == pytest.approx(-0.50)
    assert by_metric["roas"]["percent"] == pytest.approx(-0.50)
    assert "impressions" not in by_metric
    assert "clicks" not in by_metric
    assert "spend" not in by_metric
    assert "ctr" not in by_metric


def test_account_does_not_flag_exactly_15_percent():
    previous = pd.DataFrame([_row("2025-10-01", "1", "A", 1000, 100, 100.0, 10.0, 100.0)])
    at_threshold = pd.DataFrame([_row("2025-11-01", "1", "A", 1150, 100, 100.0, 10.0, 100.0)])
    over_threshold = pd.DataFrame([_row("2025-11-01", "1", "A", 1160, 100, 100.0, 10.0, 100.0)])

    at_flags = {item["metric"] for item in account_highlights(at_threshold, previous)}
    over_flags = {item["metric"] for item in account_highlights(over_threshold, previous)}

    assert "impressions" not in at_flags
    assert "impressions" in over_flags


def test_campaign_highlights_catch_generic_search_drop():
    current, previous = _months()
    flags = campaign_highlights(current, previous)

    generic = [item for item in flags if item["campaign_name"] == "Generic - Search"]
    brand = [item for item in flags if item["campaign_name"] == "Brand Search"]
    by_metric = {item["metric"]: item for item in generic}

    assert brand == []
    assert set(by_metric) == {"conversions", "cpa"}
    assert by_metric["conversions"]["percent"] == pytest.approx(-0.75)
    assert by_metric["conversions"]["current"] == pytest.approx(5.0)
    assert by_metric["conversions"]["previous"] == pytest.approx(20.0)
    assert by_metric["cpa"]["percent"] == pytest.approx(3.0)
    assert by_metric["cpa"]["current"] == pytest.approx(80.0)
    assert by_metric["cpa"]["previous"] == pytest.approx(20.0)


def test_find_highlights_includes_generic_search_drop():
    current, previous = _months()
    result = find_highlights(current, previous)

    campaign_names = {item["campaign_name"] for item in result["campaigns"]}
    account_metrics = {item["metric"] for item in result["account"]}

    assert "Generic - Search" in campaign_names
    assert "Brand Search" not in campaign_names
    assert "conversions" in account_metrics
    assert "cpa" in account_metrics
