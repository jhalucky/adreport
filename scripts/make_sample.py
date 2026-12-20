"""Generate a Google Ads-style sample CSV for local development."""

from __future__ import annotations

import csv
import random
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT_PATH = ROOT / "data" / "samples" / "google_ads_sample.csv"

START = date(2025, 10, 1)
END = date(2025, 11, 30)
SEED = 42
GENERIC_SEARCH = "Generic - Search"
GENERIC_DROP_MONTH = 11
GENERIC_CONV_FACTOR = 0.25

CAMPAIGNS = [
    {"id": "1001", "name": "Brand Search", "base_impr": 1800, "ctr": 0.045, "cpc": 18.5, "cvr": 0.06, "aov": 2200},
    {"id": "1002", "name": "Performance Max", "base_impr": 4200, "ctr": 0.018, "cpc": 12.0, "cvr": 0.04, "aov": 1600},
    {"id": "1003", "name": "Display Remarketing", "base_impr": 6500, "ctr": 0.008, "cpc": 6.5, "cvr": 0.02, "aov": 1100},
    {"id": "1004", "name": GENERIC_SEARCH, "base_impr": 2800, "ctr": 0.032, "cpc": 14.0, "cvr": 0.05, "aov": 1800},
]

HEADERS = [
    "Day",
    "Campaign ID",
    "Campaign",
    "Impr.",
    "Clicks",
    "Cost",
    "Conversions",
    "Conv. value",
]


def _format_int(value: int | None) -> str:
    if value is None:
        return "--"
    return f"{value:,}"


def _format_decimal(value: float | None) -> str:
    if value is None:
        return "--"
    return f"{value:,.2f}"


def _daterange(start: date, end: date):
    day = start
    while day <= end:
        yield day
        day += timedelta(days=1)


def _maybe_blank(rng: random.Random, chance: float) -> bool:
    return rng.random() < chance


def build_rows(rng: random.Random) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for day in _daterange(START, END):
        weekday = day.weekday()
        weekend_factor = 0.7 if weekday >= 5 else 1.0
        for campaign in CAMPAIGNS:
            jitter = rng.uniform(0.75, 1.25)
            impressions = int(campaign["base_impr"] * weekend_factor * jitter)
            if _maybe_blank(rng, 0.04):
                rows.append(
                    {
                        "Day": day.isoformat(),
                        "Campaign ID": campaign["id"],
                        "Campaign": campaign["name"],
                        "Impr.": None,
                        "Clicks": None,
                        "Cost": None,
                        "Conversions": None,
                        "Conv. value": None,
                    }
                )
                continue

            clicks = max(0, int(impressions * campaign["ctr"] * rng.uniform(0.8, 1.2)))
            spend = round(clicks * campaign["cpc"] * rng.uniform(0.85, 1.15), 2)
            conversions: float | None
            conv_value: float | None
            if clicks == 0 or _maybe_blank(rng, 0.08):
                conversions = None
                conv_value = None
            else:
                conversions = round(clicks * campaign["cvr"] * rng.uniform(0.7, 1.3), 2)
                conv_value = round(conversions * campaign["aov"] * rng.uniform(0.85, 1.15), 2)
                if campaign["name"] == GENERIC_SEARCH and day.month == GENERIC_DROP_MONTH:
                    conversions = round(conversions * GENERIC_CONV_FACTOR, 2)
                    conv_value = round(conv_value * GENERIC_CONV_FACTOR, 2)

            rows.append(
                {
                    "Day": day.isoformat(),
                    "Campaign ID": campaign["id"],
                    "Campaign": campaign["name"],
                    "Impr.": impressions,
                    "Clicks": clicks,
                    "Cost": spend,
                    "Conversions": conversions,
                    "Conv. value": conv_value,
                }
            )
    return rows


def _sum_metric(rows: list[dict[str, object]], column: str) -> float:
    total = 0.0
    for row in rows:
        value = row[column]
        if value is None:
            continue
        total += float(value)
    return total


def write_sample(path: Path, rows: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    title = "Campaign report"
    date_range = f"{START.strftime('%b %-d, %Y')} - {END.strftime('%b %-d, %Y')}"
    total_row = {
        "Day": "Total",
        "Campaign ID": "--",
        "Campaign": "--",
        "Impr.": int(_sum_metric(rows, "Impr.")),
        "Clicks": int(_sum_metric(rows, "Clicks")),
        "Cost": round(_sum_metric(rows, "Cost"), 2),
        "Conversions": round(_sum_metric(rows, "Conversions"), 2),
        "Conv. value": round(_sum_metric(rows, "Conv. value"), 2),
    }

    with path.open("w", encoding="utf-8", newline="") as handle:
        handle.write(f"{title}\n")
        handle.write(f"{date_range}\n")
        writer = csv.DictWriter(handle, fieldnames=HEADERS, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    "Day": row["Day"],
                    "Campaign ID": row["Campaign ID"],
                    "Campaign": row["Campaign"],
                    "Impr.": _format_int(row["Impr."]),  # type: ignore[arg-type]
                    "Clicks": _format_int(row["Clicks"]),  # type: ignore[arg-type]
                    "Cost": _format_decimal(row["Cost"]),  # type: ignore[arg-type]
                    "Conversions": _format_decimal(row["Conversions"]),  # type: ignore[arg-type]
                    "Conv. value": _format_decimal(row["Conv. value"]),  # type: ignore[arg-type]
                }
            )
        writer.writerow(
            {
                "Day": total_row["Day"],
                "Campaign ID": total_row["Campaign ID"],
                "Campaign": total_row["Campaign"],
                "Impr.": _format_int(total_row["Impr."]),  # type: ignore[arg-type]
                "Clicks": _format_int(total_row["Clicks"]),  # type: ignore[arg-type]
                "Cost": _format_decimal(total_row["Cost"]),  # type: ignore[arg-type]
                "Conversions": _format_decimal(total_row["Conversions"]),  # type: ignore[arg-type]
                "Conv. value": _format_decimal(total_row["Conv. value"]),  # type: ignore[arg-type]
            }
        )


def main() -> None:
    rng = random.Random(SEED)
    rows = build_rows(rng)
    write_sample(OUTPUT_PATH, rows)
    print(f"Wrote {len(rows)} data rows to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
