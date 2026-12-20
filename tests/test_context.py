import pandas as pd
import pytest

from app.reports.context import MIN_LEADS, build_context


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


def _report_df() -> pd.DataFrame:
    """October vs November. Generic - Search collapses. TinyCamp has too few leads."""
    return pd.DataFrame(
        [
            _row("2025-10-01", "1", "BestCamp", 500, 50, 100.0, 12.0, 400.0),
            _row("2025-10-01", "2", "WorstCamp", 500, 50, 100.0, 12.0, 50.0),
            _row("2025-10-01", "3", "TinyCamp", 100, 10, 10.0, 2.0, 100.0),
            _row("2025-10-01", "4", "Generic - Search", 2000, 200, 400.0, 20.0, 800.0),
            _row("2025-11-01", "1", "BestCamp", 500, 50, 100.0, 12.0, 400.0),
            _row("2025-11-01", "2", "WorstCamp", 500, 50, 100.0, 12.0, 50.0),
            _row("2025-11-01", "3", "TinyCamp", 100, 10, 10.0, 2.0, 100.0),
            _row("2025-11-01", "4", "Generic - Search", 2000, 200, 400.0, 5.0, 200.0),
        ]
    )


def test_build_context_keys_and_hand_numbers():
    ctx = build_context(_report_df(), 2025, 11, "Acme")

    assert set(ctx) == {
        "client",
        "period",
        "summary",
        "previous",
        "changes",
        "best",
        "worst",
        "highlights",
        "campaigns",
    }
    assert ctx["client"] == "Acme"
    assert ctx["period"] == {"year": 2025, "month": 11}

    # Nov: 3100 impr, 310 clicks, $610 spend, 31 conv, $750 value
    assert ctx["summary"]["impressions"] == 3100
    assert ctx["summary"]["clicks"] == 310
    assert ctx["summary"]["spend"] == pytest.approx(610.0)
    assert ctx["summary"]["conversions"] == pytest.approx(31.0)
    assert ctx["summary"]["conversion_value"] == pytest.approx(750.0)
    assert ctx["summary"]["roas"] == pytest.approx(750 / 610)

    # Oct: 3100 / 310 / 610 / 46 / 1350
    assert ctx["previous"]["conversions"] == pytest.approx(46.0)
    assert ctx["previous"]["conversion_value"] == pytest.approx(1350.0)
    assert ctx["changes"]["percent"]["conversions"] == pytest.approx((31 - 46) / 46)
    assert ctx["changes"]["absolute"]["conversions"] == pytest.approx(-15.0)


def test_best_worst_require_min_leads():
    ctx = build_context(_report_df(), 2025, 11, "Acme")
    best_names = [row["campaign_name"] for row in ctx["best"]]
    worst_names = [row["campaign_name"] for row in ctx["worst"]]
    campaign_names = [row["campaign_name"] for row in ctx["campaigns"]]

    assert MIN_LEADS == 10
    assert best_names[0] == "BestCamp"
    assert worst_names[0] == "WorstCamp"
    assert "TinyCamp" not in best_names
    assert "TinyCamp" not in worst_names
    assert "Generic - Search" not in best_names
    assert "Generic - Search" not in worst_names
    assert "TinyCamp" in campaign_names
    assert "Generic - Search" in campaign_names


def test_highlights_include_generic_search_drop():
    ctx = build_context(_report_df(), 2025, 11, "Acme")
    campaign_flags = ctx["highlights"]["campaigns"]
    generic = [
        item
        for item in campaign_flags
        if item["campaign_name"] == "Generic - Search" and item["metric"] == "conversions"
    ]
    assert generic
    assert generic[0]["percent"] == pytest.approx(-0.75)


def test_january_uses_previous_december():
    df = pd.DataFrame(
        [
            _row("2024-12-01", "1", "BestCamp", 100, 10, 20.0, 12.0, 40.0),
            _row("2025-01-01", "1", "BestCamp", 200, 20, 40.0, 24.0, 80.0),
        ]
    )
    ctx = build_context(df, 2025, 1, "Acme")
    assert ctx["summary"]["impressions"] == 200
    assert ctx["previous"]["impressions"] == 100
    assert ctx["changes"]["percent"]["impressions"] == pytest.approx(1.0)
