from pathlib import Path

import pytest

from scripts.generate_report import generate_report, parse_month


def test_parse_month():
    assert parse_month("2025-11") == (2025, 11)
    with pytest.raises(Exception):
        parse_month("2025/11")
    with pytest.raises(Exception):
        parse_month("11-2025")


def test_generate_report_writes_pdf(tmp_path: Path):
    csv_path = tmp_path / "ads.csv"
    csv_path.write_text(
        "\n".join(
            [
                "Campaign report",
                "Oct 1, 2025 - Nov 30, 2025",
                "Day,Campaign ID,Campaign,Impr.,Clicks,Cost,Conversions,Conv. value",
                "2025-10-01,1,Brand Search,100,10,20.00,12.00,40.00",
                "2025-11-01,1,Brand Search,100,10,20.00,12.00,40.00",
                "Total,--,--,200,20,40.00,24.00,80.00",
                "",
            ]
        ),
        encoding="utf-8",
    )
    output_dir = tmp_path / "reports"
    path = generate_report(csv_path, "Acme Co", 2025, 11, output_dir=output_dir)

    assert path == output_dir / "Acme-Co_2025-11.pdf"
    assert path.exists()
    assert path.read_bytes()[:4] == b"%PDF"
