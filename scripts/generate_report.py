"""Generate a monthly lead-generation PDF report from a Google Ads CSV."""

from __future__ import annotations

import argparse
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.connectors.csv_loader import load_google_ads_csv
from app.reports.context import build_context
from app.reports.render import render_pdf

OUTPUT_DIR = ROOT / "output"


def parse_month(value: str) -> tuple[int, int]:
    try:
        parsed = datetime.strptime(value, "%Y-%m")
    except ValueError as exc:
        raise argparse.ArgumentTypeError("month must be YYYY-MM") from exc
    return parsed.year, parsed.month


def generate_report(
    csv_path: Path,
    client: str,
    year: int,
    month: int,
    output_dir: Path = OUTPUT_DIR,
) -> Path:
    df = load_google_ads_csv(csv_path)
    context = build_context(df, year, month, client)
    filename = f"{_slug(client)}_{year:04d}-{month:02d}.pdf"
    return render_pdf(context, output_dir / filename)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate a monthly ad performance PDF.")
    parser.add_argument("--csv", required=True, type=Path, help="path to the CSV file")
    parser.add_argument("--client", required=True, help="client name")
    parser.add_argument("--month", required=True, type=parse_month, help="report month, YYYY-MM")
    return parser


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    year, month = args.month
    path = generate_report(args.csv, args.client, year, month)
    print(path)


def _slug(client: str) -> str:
    slug = "".join(ch if ch.isalnum() else "-" for ch in client.strip())
    while "--" in slug:
        slug = slug.replace("--", "-")
    return slug.strip("-") or "client"


if __name__ == "__main__":
    main()
