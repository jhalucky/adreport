"""Turn report context numbers into plain English sentences. No LLM calls."""

from __future__ import annotations

import math

METRIC_LABELS = {
    "spend": "spend",
    "conversions": "leads",
    "cpa": "cost per lead (CPL)",
    "impressions": "impressions",
    "clicks": "clicks",
    "conversion_value": "conversion value",
    "ctr": "CTR",
    "cpc": "CPC",
    "conversion_rate": "conversion rate",
    "roas": "ROAS",
}


def spend_sentence(summary: dict | None, changes: dict | None) -> str:
    amount = _get(summary, "spend")
    if _missing(amount):
        return "Total spend was not available."
    return f"Total spend was {_inr(amount)}, {_signed_change(_change_percent(changes, 'spend'))}."


def leads_sentence(summary: dict | None, changes: dict | None) -> str:
    leads = _get(summary, "conversions")
    if _missing(leads):
        return "Total leads were not available."
    return (
        f"Total leads were {_indian_number(leads)}, "
        f"{_signed_change(_change_percent(changes, 'conversions'))}."
    )


def cpl_sentence(summary: dict | None, changes: dict | None) -> str:
    cpl = _get(summary, "cpa")
    if _missing(cpl):
        return "Cost per lead (CPL) was not available."
    return (
        f"Cost per lead (CPL) was {_inr(cpl)}, "
        f"{_signed_change(_change_percent(changes, 'cpa'))}."
    )


def best_worst_sentence(best: list[dict] | None, worst: list[dict] | None) -> str:
    return f"{_campaign_sentence(best, 'best')} {_campaign_sentence(worst, 'worst')}"


def highlight_sentences(highlights: dict | None) -> list[str]:
    if not highlights:
        return []
    sentences = []
    for item in highlights.get("account") or []:
        sentences.append(_account_highlight(item))
    for item in highlights.get("campaigns") or []:
        sentences.append(_campaign_highlight(item))
    return sentences


def _campaign_sentence(rows: list[dict] | None, kind: str) -> str:
    if not rows:
        return f"The {kind} campaign was not available."
    row = rows[0]
    name = row.get("campaign_name") or "not available"
    leads = row.get("conversions")
    cpl = row.get("cpa")
    leads_text = "not available" if _missing(leads) else _indian_number(leads)
    if _missing(cpl):
        return f"The {kind} campaign was {name} with {leads_text} leads."
    return f"The {kind} campaign was {name} with {leads_text} leads at a CPL of {_inr(cpl)}."


def _account_highlight(item: dict) -> str:
    metric = item.get("metric")
    label = METRIC_LABELS.get(metric, metric or "metric")
    percent = item.get("percent")
    verb = "were" if metric == "conversions" else "was"
    if _missing(percent):
        return f"{_cap(label)} change was not available."
    return f"{_cap(label)} {verb} {_signed_change(percent)}."


def _campaign_highlight(item: dict) -> str:
    name = item.get("campaign_name") or "not available"
    metric = item.get("metric")
    label = METRIC_LABELS.get(metric, metric or "metric")
    percent = item.get("percent")
    verb = "were" if metric == "conversions" else "was"
    if _missing(percent):
        return f"{name} {label} change was not available."
    return f"{name} {label} {verb} {_signed_change(percent)}."


def _signed_change(percent: float | None) -> str:
    if _missing(percent):
        return "month-over-month change not available"
    if percent > 0:
        return f"up {_percent_text(percent)} from last month"
    if percent < 0:
        return f"down {_percent_text(percent)} from last month"
    return "unchanged from last month"


def _percent_text(percent: float) -> str:
    return f"{abs(percent) * 100:.1f}%"


def _change_percent(changes: dict | None, metric: str) -> float | None:
    if not changes:
        return None
    return (changes.get("percent") or {}).get(metric)


def _get(summary: dict | None, key: str):
    if not summary:
        return None
    return summary.get(key)


def _inr(value: float | int) -> str:
    return f"₹{_indian_number(value)}"


def _indian_number(value: float | int) -> str:
    number = int(round(float(value)))
    sign = "-" if number < 0 else ""
    digits = str(abs(number))
    if len(digits) <= 3:
        return f"{sign}{digits}"
    last_three = digits[-3:]
    rest = digits[:-3]
    groups = []
    while rest:
        groups.append(rest[-2:])
        rest = rest[:-2]
    grouped = ",".join([*reversed(groups), last_three])
    return f"{sign}{grouped}"


def _cap(text: str) -> str:
    if not text:
        return text
    return f"{text[0].upper()}{text[1:]}"


def _missing(value) -> bool:
    if value is None:
        return True
    try:
        return isinstance(value, float) and math.isnan(value)
    except TypeError:
        return False
