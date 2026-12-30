"""Tests for v5.9.0 multi-tab Final Analysis Data (.xlsx) sheet exporter."""

import base64
import io

import openpyxl

from backend.api.server import handle_api_request


def _sample_extracted():
    return {
        "trend": {
            "source": "overview-trend.xlsx",
            "baseline_month": "2025-12",
            "final_month": "2026-12",
            "traffic_baseline": 7806,
            "traffic_final": 4299,
        },
        "gsc": {
            "source": "Search Performance.xlsx",
            "baseline_clicks": 367,
            "final_clicks": 498,
        },
        "pos": {
            "source": "organic.Positions-us.xlsx",
            "organic_total_prev": 1316,
            "organic_total_final": 1349,
            "top10_prev": 269,
            "top10_final": 273,
            "prev_buckets": {"1_3": 87, "4_10": 182, "11_20": 218, "21_100": 829},
            "final_buckets": {"1_3": 89, "4_10": 184, "11_20": 225, "21_100": 851},
            "top_10_keywords": [
                {
                    "keyword": "la jolla hotels",
                    "volume": 12100,
                    "prev": 2,
                    "final": 2,
                    "url": "https://hotellajolla.com/",
                }
            ],
        },
        "bl": {"source": "backlinks_refdomains.xlsx", "ref_domains": 2696, "backlinks": 3866},
        "ai_pdf": {"source": "Domain Overview.pdf", "authority_score": 28, "authority_label": "Good"},
        "audit": {"source": "Technical Site Audit.pdf", "site_health_pct": 92, "broken": 0},
        "sf": {"source": "internal_all.csv", "indexable_html": 23, "total_urls": 123},
        "vs_mhtml": {
            "source": "Visibility Suite.mhtml",
            "date_range": "Dec 1 – 30, 2026",
            "visibility_pct": 81.0,
            "visibility_baseline_pct": 67.0,
            "visibility_rank": 1,
            "comp_count": 4,
            "sov_pct": 59.97,
            "sov_baseline_pct": 56.69,
            "mentions": 424,
            "reputation_score": 66.16,
            "reputation_vs_comp": -3.59,
            "competitors": [
                {
                    "rank": 1,
                    "brand": "Hotel La Jolla",
                    "domain": "hotellajolla.com",
                    "is_you": True,
                    "visibility_pct": 81.0,
                    "visibility_delta_pts": 14.0,
                    "sov_pct": 59.97,
                    "sov_delta_pts": 3.28,
                    "mentions": 424,
                    "citations": 154,
                },
                {
                    "rank": 2,
                    "brand": "La Valencia Hotel",
                    "domain": "lavalencia.com",
                    "is_you": False,
                    "visibility_pct": 53.5,
                    "visibility_delta_pts": 2.0,
                    "sov_pct": 40.03,
                    "sov_delta_pts": -3.28,
                    "mentions": 283,
                    "citations": 90,
                },
            ],
        },
    }


def test_export_sheet_api_returns_valid_xlsx_with_live_formulas():
    status, body = handle_api_request(
        "POST",
        "/api/export-sheet",
        {
            "client": "Hotel La Jolla",
            "domain": "hotellajolla.com",
            "extracted": _sample_extracted(),
        },
    )
    assert status == 200
    assert body["ok"] is True
    assert body["filename"] == "hotel_la_jolla_final_analysis_data.xlsx"
    assert (
        body["content_type"]
        == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

    raw = base64.b64decode(body["content_b64"])
    assert raw[:2] == b"PK"

    wb = openpyxl.load_workbook(io.BytesIO(raw), data_only=False)
    assert wb.sheetnames == ["COPY_TO_AI", "Raw_Data_Sources"]

    ws = wb["COPY_TO_AI"]
    all_values = [cell.value for row in ws.iter_rows() for cell in row if cell.value is not None]
    text_values = [str(v) for v in all_values]

    # Zero Excel error tokens emitted
    for bad in ("#ERROR!", "#REF!", "#DIV/0!", "#VALUE!", "#NAME?"):
        assert not any(bad in t for t in text_values)

    # Live formulas present for delta, IFERROR pct, SUM reconciliation, and keyword change
    assert any(t.startswith("=C") and "-B" in t for t in text_values)
    assert any(t.startswith("=IFERROR(") for t in text_values)
    assert any(t.startswith("=SUM(") for t in text_values)
    assert any("Increased " in t and "Fell " in t for t in text_values)

    # All 7 sections present (full parity with Hotel La Jolla Google Sheet)
    for sec in (
        "SECTION 1 — FINAL AT A GLANCE / DASHBOARD",
        "SECTION 2 — ORGANIC TREND",
        "SECTION 3 — KEYWORD PORTFOLIO (US Organic Export)",
        "SECTION 4 — TOP 10 US ORGANIC KEYWORDS BY VOLUME",
        "SECTION 5 — AI VISIBILITY & SENTIMENT BY PLATFORM",
        "SECTION 6 — AI SHARE OF VOICE & COMPETITORS (Visibility Suite .mhtml)",
        "SECTION 7 — DATA SOURCES & MISSING ITEMS",
    ):
        assert any(sec in t for t in text_values), f"Missing {sec}"

    # Real Visibility Suite rows included
    assert any("Hotel La Jolla" in t for t in text_values)
    assert any("La Valencia Hotel" in t for t in text_values)

    ws_raw = wb["Raw_Data_Sources"]
    assert ws_raw.max_row == 9  # header + 8 populated slots


def test_export_sheet_handles_empty_extracted_without_fabricating():
    status, body = handle_api_request(
        "POST",
        "/api/export-sheet",
        {"client": "Empty Client", "domain": ""},
    )
    assert status == 200
    raw = base64.b64decode(body["content_b64"])
    wb = openpyxl.load_workbook(io.BytesIO(raw), data_only=False)
    ws = wb["COPY_TO_AI"]
    flat = [str(cell.value) for row in ws.iter_rows() for cell in row if cell.value is not None]
    assert "[ ]" in flat
    assert wb["Raw_Data_Sources"].max_row == 1
