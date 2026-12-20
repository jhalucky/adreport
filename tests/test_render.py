from pathlib import Path

from app.reports.render import CHANGE_COLORS, inr_filter, leads_filter, render_html, render_pdf


def _context() -> dict:
    return {
        "client": "Acme",
        "period": {"year": 2025, "month": 11},
        "summary": {
            "spend": 482300,
            "conversions": 1234.6,
            "cpa": 391,
            "conversion_rate": 0.08,
        },
        "previous": {
            "spend": 468000,
            "conversions": 1100.4,
            "cpa": 425,
            "conversion_rate": 0.07,
        },
        "changes": {
            "percent": {
                "spend": 0.031,
                "conversions": 0.122,
                "cpa": -0.08,
                "conversion_rate": 0.143,
            }
        },
        "highlights": {
            "account": [{"metric": "conversions", "percent": 0.122}],
            "campaigns": [
                {
                    "campaign_name": "Generic - Search",
                    "metric": "conversions",
                    "percent": -0.731,
                }
            ],
        },
        "campaigns": [
            {
                "campaign_name": "Brand Search",
                "spend": 10000,
                "conversions": 40.4,
                "cpa": 250,
            },
            {
                "campaign_name": "Generic - Search",
                "spend": 50000,
                "conversions": 12345.6,
                "cpa": 2500,
            },
        ],
    }


def test_inr_filter_indian_format():
    assert inr_filter(482300) == "₹4,82,300"
    assert inr_filter(None) == "not available"


def test_leads_filter_rounds_and_groups():
    assert leads_filter(31.63) == "32"
    assert leads_filter(1234.6) == "1,235"
    assert leads_filter(12345.6) == "12,346"
    assert leads_filter(None) == "not available"


def test_render_html_layout_and_numbers():
    html = render_html(_context())

    assert "Acme" in html
    assert "November 2025" in html
    assert "Ad Report" in html
    assert "Spend" in html
    assert "Leads" in html
    assert "CPL" in html
    assert "Conversion rate" in html
    assert "₹4,82,300" in html
    assert "Last month ₹4,68,000" in html
    assert "1,235" in html
    assert "Last month 1,100" in html
    assert "Key highlights" in html
    assert "Generic - Search leads were down 73.1% from last month." in html
    assert "Notes from your account manager" in html
    notes = html.split("Notes from your account manager", 1)[1].split("</section>", 1)[0]
    assert "notes-box" in notes
    assert "<ul" not in notes
    assert "<li" not in notes
    assert "page-break-inside: avoid" in html
    assert "fonts.googleapis.com" not in html
    assert "cdn" not in html.lower()

    spend_color = CHANGE_COLORS["spend"]["up"]
    leads_up = CHANGE_COLORS["leads"]["up"]
    cpl_down = CHANGE_COLORS["cpl"]["down"]
    assert f"color: {spend_color}" in html
    assert f"color: {leads_up}" in html
    assert f"color: {cpl_down}" in html
    assert CHANGE_COLORS["leads"]["up"] != CHANGE_COLORS["leads"]["down"]
    assert CHANGE_COLORS["spend"]["up"] == CHANGE_COLORS["spend"]["down"]
    assert CHANGE_COLORS["cpl"]["up"] == CHANGE_COLORS["leads"]["down"]
    assert CHANGE_COLORS["cpl"]["down"] == CHANGE_COLORS["leads"]["up"]


def test_campaign_table_sorted_by_spend():
    html = render_html(_context())
    tbody = html.split("<tbody>", 1)[1].split("</tbody>", 1)[0]
    assert tbody.index("Generic - Search") < tbody.index("Brand Search")
    assert "₹50,000" in html
    assert "₹10,000" in html
    assert ">12,346<" in tbody
    assert ">40<" in tbody
    assert "40.4" not in tbody
    assert "12345.6" not in tbody


def test_render_pdf_creates_folder_and_file(tmp_path: Path):
    output = tmp_path / "out" / "nested" / "report.pdf"
    result = render_pdf(_context(), output)

    assert result == output
    assert output.exists()
    assert output.read_bytes()[:4] == b"%PDF"
