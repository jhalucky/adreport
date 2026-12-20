import pandas as pd
import pytest

from app.metrics.calculations import (
    by_campaign,
    filter_month,
    month_over_month,
    summarize,
    top_bottom_campaigns,
)


def _ads_df() -> pd.DataFrame:
    """Tiny frame with round numbers so expected values are obvious.

    November
      Alpha:  200 impr, 20 clicks, $40 spend, 4 conv, $120 value
              ctr=0.10  cpc=2  cpa=10  cvr=0.20  roas=3.0
      Beta:   200 impr, 10 clicks, $40 spend, 1 conv, $40 value
              ctr=0.05  cpc=4  cpa=40  cvr=0.10  roas=1.0
      Gamma:  400 impr, 40 clicks, $80 spend, 8 conv, $40 value
              ctr=0.10  cpc=2  cpa=10  cvr=0.20  roas=0.5
      Empty:    0 impr,  0 clicks, $0 spend, 0 conv, $0 value
              all ratios None

    December
      Alpha:   50 impr,  5 clicks, $10 spend, 1 conv, $15 value
    """
    return pd.DataFrame(
        {
            "date": pd.to_datetime(
                [
                    "2025-11-01",
                    "2025-11-10",
                    "2025-11-15",
                    "2025-11-20",
                    "2025-11-25",
                    "2025-12-01",
                ]
            ),
            "platform": ["google"] * 6,
            "campaign_id": ["A", "A", "B", "C", "E", "A"],
            "campaign_name": ["Alpha", "Alpha", "Beta", "Gamma", "Empty", "Alpha"],
            "impressions": [100, 100, 200, 400, 0, 50],
            "clicks": [10, 10, 10, 40, 0, 5],
            "spend": [20.0, 20.0, 40.0, 80.0, 0.0, 10.0],
            "conversions": [2.0, 2.0, 1.0, 8.0, 0.0, 1.0],
            "conversion_value": [60.0, 60.0, 40.0, 40.0, 0.0, 15.0],
        }
    )


@pytest.fixture
def ads_df() -> pd.DataFrame:
    return _ads_df()


def test_filter_month_keeps_only_requested_month(ads_df):
    nov = filter_month(ads_df, 2025, 11)
    dec = filter_month(ads_df, 2025, 12)
    empty = filter_month(ads_df, 2024, 1)

    assert len(nov) == 5
    assert (nov["date"].dt.month == 11).all()
    assert len(dec) == 1
    assert dec.iloc[0]["campaign_id"] == "A"
    assert dec.iloc[0]["impressions"] == 50
    assert empty.empty


def test_summarize_matches_hand_calculation(ads_df):
    nov = filter_month(ads_df, 2025, 11)
    result = summarize(nov)

    # 200+200+400+0
    assert result["impressions"] == 800
    # 20+10+40+0
    assert result["clicks"] == 70
    # 40+40+80+0
    assert result["spend"] == pytest.approx(160.0)
    # 4+1+8+0
    assert result["conversions"] == pytest.approx(13.0)
    # 120+40+40+0
    assert result["conversion_value"] == pytest.approx(200.0)

    assert result["ctr"] == pytest.approx(70 / 800)
    assert result["cpc"] == pytest.approx(160 / 70)
    assert result["cpa"] == pytest.approx(160 / 13)
    assert result["conversion_rate"] == pytest.approx(13 / 70)
    assert result["roas"] == pytest.approx(200 / 160)


def test_summarize_zero_denominators_return_none():
    df = pd.DataFrame(
        {
            "date": pd.to_datetime(["2025-11-01"]),
            "platform": ["google"],
            "campaign_id": ["Z"],
            "campaign_name": ["Zero"],
            "impressions": [0],
            "clicks": [0],
            "spend": [0.0],
            "conversions": [0.0],
            "conversion_value": [0.0],
        }
    )
    result = summarize(df)

    assert result["impressions"] == 0
    assert result["clicks"] == 0
    assert result["spend"] == 0.0
    assert result["conversions"] == 0.0
    assert result["conversion_value"] == 0.0
    assert result["ctr"] is None
    assert result["cpc"] is None
    assert result["cpa"] is None
    assert result["conversion_rate"] is None
    assert result["roas"] is None


def test_by_campaign_matches_hand_calculation(ads_df):
    nov = filter_month(ads_df, 2025, 11)
    got = by_campaign(nov).set_index("campaign_id")

    assert list(got.index) == ["A", "B", "C", "E"]
    assert got.loc["A", "campaign_name"] == "Alpha"
    assert got.loc["A", "impressions"] == 200
    assert got.loc["A", "clicks"] == 20
    assert got.loc["A", "spend"] == pytest.approx(40.0)
    assert got.loc["A", "conversions"] == pytest.approx(4.0)
    assert got.loc["A", "conversion_value"] == pytest.approx(120.0)
    assert got.loc["A", "ctr"] == pytest.approx(0.10)
    assert got.loc["A", "cpc"] == pytest.approx(2.0)
    assert got.loc["A", "cpa"] == pytest.approx(10.0)
    assert got.loc["A", "conversion_rate"] == pytest.approx(0.20)
    assert got.loc["A", "roas"] == pytest.approx(3.0)

    assert got.loc["B", "roas"] == pytest.approx(1.0)
    assert got.loc["B", "ctr"] == pytest.approx(0.05)
    assert got.loc["B", "cpc"] == pytest.approx(4.0)

    assert got.loc["C", "roas"] == pytest.approx(0.5)
    assert got.loc["C", "impressions"] == 400

    assert got.loc["E", "impressions"] == 0
    assert got.loc["E", "ctr"] is None
    assert got.loc["E", "cpc"] is None
    assert got.loc["E", "cpa"] is None
    assert got.loc["E", "conversion_rate"] is None
    assert got.loc["E", "roas"] is None


def test_month_over_month_absolute_and_percent():
    current = {
        "impressions": 200,
        "clicks": 20,
        "spend": 40.0,
        "conversions": 4.0,
        "conversion_value": 120.0,
        "ctr": 0.10,
        "cpc": 2.0,
        "cpa": 10.0,
        "conversion_rate": 0.20,
        "roas": 3.0,
    }
    previous = {
        "impressions": 100,
        "clicks": 10,
        "spend": 20.0,
        "conversions": 2.0,
        "conversion_value": 40.0,
        "ctr": 0.10,
        "cpc": 2.0,
        "cpa": 10.0,
        "conversion_rate": 0.20,
        "roas": 2.0,
    }

    result = month_over_month(current, previous)
    absolute = result["absolute"]
    percent = result["percent"]

    assert absolute["impressions"] == 100
    assert percent["impressions"] == pytest.approx(1.0)
    assert absolute["clicks"] == 10
    assert percent["clicks"] == pytest.approx(1.0)
    assert absolute["spend"] == pytest.approx(20.0)
    assert percent["spend"] == pytest.approx(1.0)
    assert absolute["conversion_value"] == pytest.approx(80.0)
    assert percent["conversion_value"] == pytest.approx(2.0)
    assert absolute["ctr"] == pytest.approx(0.0)
    assert percent["ctr"] == pytest.approx(0.0)
    assert absolute["roas"] == pytest.approx(1.0)
    assert percent["roas"] == pytest.approx(0.5)


def test_month_over_month_safe_division():
    current = {"impressions": 10, "ctr": 0.1, "roas": None}
    previous = {"impressions": 0, "ctr": None, "roas": 2.0}

    result = month_over_month(current, previous)

    assert result["absolute"]["impressions"] == 10
    assert result["percent"]["impressions"] is None
    assert result["absolute"]["ctr"] is None
    assert result["percent"]["ctr"] is None
    assert result["absolute"]["roas"] is None
    assert result["percent"]["roas"] is None


def test_top_bottom_campaigns_by_roas(ads_df):
    nov = filter_month(ads_df, 2025, 11)
    result = top_bottom_campaigns(nov, "roas", n=2)

    # Empty (None roas) is excluded. Remaining: Alpha 3.0, Beta 1.0, Gamma 0.5
    assert list(result["top"]["campaign_id"]) == ["A", "B"]
    assert list(result["top"]["campaign_name"]) == ["Alpha", "Beta"]
    assert list(result["bottom"]["campaign_id"]) == ["C", "B"]
    assert list(result["bottom"]["campaign_name"]) == ["Gamma", "Beta"]
    assert result["top"].iloc[0]["roas"] == pytest.approx(3.0)
    assert result["bottom"].iloc[0]["roas"] == pytest.approx(0.5)


def test_top_bottom_campaigns_rejects_unknown_metric(ads_df):
    with pytest.raises(ValueError, match="Unknown metric"):
        top_bottom_campaigns(ads_df, "not_a_metric")
