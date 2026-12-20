import pandas as pd
import pytest

from app.metrics.highlights import (
    MAX_HIGHLIGHTS,
    MIN_LEADS,
    MIN_SPEND_SHARE,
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
    """Brand is flat. Generic - Search drops but stays large enough to flag."""
    previous = pd.DataFrame(
        [
            _row("2025-10-01", "1001", "Brand Search", 1000, 100, 200.0, 10.0, 400.0),
            _row("2025-10-01", "1004", "Generic - Search", 2000, 200, 400.0, 20.0, 800.0),
        ]
    )
    current = pd.DataFrame(
        [
            _row("2025-11-01", "1001", "Brand Search", 1000, 100, 200.0, 10.0, 400.0),
            _row("2025-11-01", "1004", "Generic - Search", 2000, 200, 400.0, 10.0, 200.0),
        ]
    )
    return current, previous


def test_account_skips_summary_card_metrics():
    current, previous = _months()
    flags = account_highlights(current, previous)
    by_metric = {item["metric"]: item for item in flags}

    assert "conversions" not in by_metric
    assert "cpa" not in by_metric
    assert "conversion_rate" not in by_metric
    assert by_metric["conversion_value"]["percent"] == pytest.approx(-0.50)
    assert by_metric["roas"]["percent"] == pytest.approx(-0.50)


def test_find_highlights_is_campaigns_only():
    current, previous = _months()
    result = find_highlights(current, previous)

    assert result["account"] == []
    names = {item["campaign_name"] for item in result["campaigns"]}
    metrics = {item["metric"] for item in result["campaigns"]}
    assert names == {"Generic - Search"}
    assert metrics == {"conversions", "cpa"}
    assert len(result["campaigns"]) <= MAX_HIGHLIGHTS


def test_campaign_highlights_catch_generic_search_drop():
    current, previous = _months()
    flags = campaign_highlights(current, previous)
    by_metric = {item["metric"]: item for item in flags}

    assert {item["campaign_name"] for item in flags} == {"Generic - Search"}
    assert by_metric["conversions"]["percent"] == pytest.approx(-0.50)
    assert by_metric["conversions"]["current"] == pytest.approx(10.0)
    assert by_metric["conversions"]["previous"] == pytest.approx(20.0)
    assert by_metric["cpa"]["percent"] == pytest.approx(1.0)
    assert by_metric["cpa"]["current"] == pytest.approx(40.0)


def test_small_campaigns_are_ignored():
    previous = pd.DataFrame(
        [
            _row("2025-10-01", "1", "Big", 5000, 500, 1000.0, 50.0, 2000.0),
            _row("2025-10-01", "2", "FewLeads", 2000, 200, 400.0, 20.0, 100.0),
            _row("2025-10-01", "3", "LowSpend", 500, 50, 20.0, 12.0, 40.0),
        ]
    )
    current = pd.DataFrame(
        [
            _row("2025-11-01", "1", "Big", 5000, 500, 1000.0, 50.0, 2000.0),
            _row("2025-11-01", "2", "FewLeads", 2000, 200, 400.0, 5.0, 20.0),
            _row("2025-11-01", "3", "LowSpend", 500, 50, 20.0, 30.0, 40.0),
        ]
    )
    flags = campaign_highlights(current, previous)
    names = {item["campaign_name"] for item in flags}

    assert MIN_LEADS == 10
    assert MIN_SPEND_SHARE == 0.05
    assert "FewLeads" not in names
    assert "LowSpend" not in names
    assert "Big" not in names


def test_keeps_top_highlights_by_change_size():
    previous_rows = []
    current_rows = []
    drops = [0.50, 0.45, 0.40, 0.35, 0.30, 0.20]
    for i, drop in enumerate(drops, start=1):
        previous_rows.append(
            _row("2025-10-01", str(i), f"Camp {i}", 1000, 100, 200.0, 40.0, 400.0)
        )
        current_rows.append(
            _row(
                "2025-11-01",
                str(i),
                f"Camp {i}",
                1000,
                100,
                200.0,
                40.0 * (1 - drop),
                400.0,
            )
        )
    flags = campaign_highlights(pd.DataFrame(current_rows), pd.DataFrame(previous_rows))
    percents = [abs(item["percent"]) for item in flags]

    assert MAX_HIGHLIGHTS == 5
    assert len(flags) == 5
    assert percents == sorted(percents, reverse=True)
    assert percents[0] == pytest.approx(1.0)
