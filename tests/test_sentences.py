from app.reports.sentences import (
    best_worst_sentence,
    cpl_sentence,
    highlight_sentences,
    leads_sentence,
    spend_sentence,
)


def test_spend_sentence_up():
    summary = {"spend": 482300}
    changes = {"percent": {"spend": 0.031}}
    assert (
        spend_sentence(summary, changes)
        == "Total spend was ₹4,82,300, up 3.1% from last month."
    )


def test_spend_sentence_down_and_indian_grouping():
    summary = {"spend": 1234567}
    changes = {"percent": {"spend": -0.052}}
    assert (
        spend_sentence(summary, changes)
        == "Total spend was ₹12,34,567, down 5.2% from last month."
    )


def test_spend_sentence_none_value():
    assert spend_sentence({"spend": None}, {"percent": {"spend": 0.1}}) == (
        "Total spend was not available."
    )
    assert spend_sentence({"spend": 1000}, {"percent": {"spend": None}}) == (
        "Total spend was ₹1,000, month-over-month change not available."
    )


def test_leads_sentence():
    summary = {"conversions": 1234}
    changes = {"percent": {"conversions": 0.12}}
    assert (
        leads_sentence(summary, changes)
        == "Total leads were 1,234, up 12.0% from last month."
    )
    assert leads_sentence({"conversions": None}, {"percent": {}}) == (
        "Total leads were not available."
    )


def test_cpl_sentence():
    summary = {"cpa": 2150}
    changes = {"percent": {"cpa": -0.04}}
    assert (
        cpl_sentence(summary, changes)
        == "Cost per lead (CPL) was ₹2,150, down 4.0% from last month."
    )
    assert cpl_sentence({"cpa": None}, {"percent": {"cpa": 0.1}}) == (
        "Cost per lead (CPL) was not available."
    )


def test_best_worst_sentence():
    best = [{"campaign_name": "Brand Search", "conversions": 120, "cpa": 1800}]
    worst = [{"campaign_name": "Generic - Search", "conversions": 31, "cpa": 10807}]
    assert best_worst_sentence(best, worst) == (
        "The best campaign was Brand Search with 120 leads at a CPL of ₹1,800. "
        "The worst campaign was Generic - Search with 31 leads at a CPL of ₹10,807."
    )


def test_best_worst_sentence_missing():
    assert best_worst_sentence([], None) == (
        "The best campaign was not available. The worst campaign was not available."
    )
    assert best_worst_sentence(
        [{"campaign_name": "Brand Search", "conversions": None, "cpa": None}],
        [{"campaign_name": None, "conversions": 10, "cpa": 100}],
    ) == (
        "The best campaign was Brand Search with not available leads. "
        "The worst campaign was not available with 10 leads at a CPL of ₹100."
    )


def test_highlight_sentences_generic_search_drop():
    highlights = {
        "account": [
            {"metric": "conversions", "percent": -0.297},
            {"metric": "cpa", "percent": 0.322},
        ],
        "campaigns": [
            {
                "campaign_name": "Generic - Search",
                "metric": "conversions",
                "percent": -0.731,
            },
            {
                "campaign_name": "Generic - Search",
                "metric": "cpa",
                "percent": 2.452,
            },
        ],
    }
    assert highlight_sentences(highlights) == [
        "Leads were down 29.7% from last month.",
        "Cost per lead (CPL) was up 32.2% from last month.",
        "Generic - Search leads were down 73.1% from last month.",
        "Generic - Search cost per lead (CPL) was up 245.2% from last month.",
    ]


def test_highlight_sentences_none_and_empty():
    assert highlight_sentences(None) == []
    assert highlight_sentences({"account": [], "campaigns": []}) == []
    assert highlight_sentences(
        {"account": [{"metric": "spend", "percent": None}], "campaigns": []}
    ) == ["Spend change was not available."]
