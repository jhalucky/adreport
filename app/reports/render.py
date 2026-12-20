"""Render the monthly lead-generation report to HTML and PDF."""

from __future__ import annotations

import calendar
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape
from weasyprint import HTML

from app.reports.sentences import (
    _indian_number,
    _inr,
    _missing,
    highlight_sentences,
)

TEMPLATES_DIR = Path(__file__).resolve().parent / "templates"
AGENCY_NAME = "Ad Report"

# Leads up = green, down = red. CPL down = green, up = red. Spend is always grey.
CHANGE_COLORS = {
    "spend": {"up": "#5c5c5c", "down": "#5c5c5c"},
    "leads": {"up": "#1b7f4e", "down": "#b42318"},
    "cpl": {"up": "#b42318", "down": "#1b7f4e"},
    "conversion_rate": {"up": "#1b7f4e", "down": "#b42318"},
}

_CARDS = (
    {"key": "spend", "label": "Spend", "metric": "spend", "kind": "inr"},
    {"key": "leads", "label": "Leads", "metric": "conversions", "kind": "number"},
    {"key": "cpl", "label": "CPL", "metric": "cpa", "kind": "inr"},
    {
        "key": "conversion_rate",
        "label": "Conversion rate",
        "metric": "conversion_rate",
        "kind": "rate",
    },
)


def render_html(context: dict) -> str:
    env = Environment(
        loader=FileSystemLoader(TEMPLATES_DIR),
        autoescape=select_autoescape(["html", "xml"]),
    )
    env.filters["inr"] = inr_filter
    env.filters["leads"] = leads_filter
    template = env.get_template("report.html")
    return template.render(
        client=context.get("client") or "not available",
        agency=context.get("agency") or AGENCY_NAME,
        period_label=_period_label(context.get("period")),
        cards=_summary_cards(context),
        highlight_list=highlight_sentences(context.get("highlights")),
        campaigns=_campaigns_by_spend(context.get("campaigns")),
    )


def render_pdf(context: dict, output_path: str | Path) -> Path:
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    HTML(string=render_html(context), base_url=str(TEMPLATES_DIR)).write_pdf(output)
    return output


def inr_filter(value) -> str:
    if _missing(value):
        return "not available"
    return _inr(value)


def leads_filter(value) -> str:
    if _missing(value):
        return "not available"
    return _indian_number(value)


def _period_label(period: dict | None) -> str:
    if not period:
        return "not available"
    year = period.get("year")
    month = period.get("month")
    if not year or not month or month not in range(1, 13):
        return "not available"
    return f"{calendar.month_name[month]} {year}"


def _summary_cards(context: dict) -> list[dict]:
    summary = context.get("summary") or {}
    previous = context.get("previous") or {}
    percents = (context.get("changes") or {}).get("percent") or {}
    cards = []
    for spec in _CARDS:
        metric = spec["metric"]
        percent = percents.get(metric)
        raw_leads = spec["kind"] == "number"
        cards.append(
            {
                "label": spec["label"],
                "kind": spec["kind"],
                "current": (
                    summary.get(metric)
                    if raw_leads
                    else _format_metric(summary.get(metric), spec["kind"])
                ),
                "previous": (
                    previous.get(metric)
                    if raw_leads
                    else _format_metric(previous.get(metric), spec["kind"])
                ),
                "change": _format_change(percent),
                "color": _change_color(spec["key"], percent),
            }
        )
    return cards


def _campaigns_by_spend(campaigns: list[dict] | None) -> list[dict]:
    rows = list(campaigns or [])
    return sorted(rows, key=lambda row: row.get("spend") or 0, reverse=True)


def _format_metric(value, kind: str) -> str:
    if _missing(value):
        return "not available"
    if kind == "inr":
        return _inr(value)
    if kind == "rate":
        return f"{float(value) * 100:.1f}%"
    return _indian_number(value)


def _format_change(percent) -> str:
    if _missing(percent):
        return "not available"
    if percent > 0:
        return f"+{percent * 100:.1f}%"
    if percent < 0:
        return f"{percent * 100:.1f}%"
    return "0.0%"


def _change_color(card_key: str, percent) -> str:
    palette = CHANGE_COLORS[card_key]
    if _missing(percent) or percent == 0:
        return palette["up"]
    if percent > 0:
        return palette["up"]
    return palette["down"]
