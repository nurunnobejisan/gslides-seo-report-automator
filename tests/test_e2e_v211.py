"""End-to-end acceptance test for the 7-file client SEO data processing workflow (v2.11.0)."""

import io

import openpyxl

from backend.api.server import REPORT_HISTORY, REPORT_STORE, handle_api_request
from backend.ingestion.data_merger import merge_metric_records
from backend.ingestion.extraction_engine import extract_file
from backend.ingestion.file_requirements import evaluate_checklist


def _make_keyword_rankings_xlsx() -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Keywords"
    ws.append(["Keyword", "Current Position", "Previous Position", "Search Volume"])
    ws.append(["hotel fort worth", 4, 12, 1900])
    ws.append(["downtown hotel", 9, 15, 880])
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def test_end_to_end_seven_file_client_workflow():
    REPORT_HISTORY.clear()
    REPORT_STORE.clear()

    files = [
        ("organic_traffic.csv", b"Date,Organic Sessions,Organic Users\n2026-01,7400,5200\n2026-12,8300,6100\n"),
        ("gsc_performance.csv", b"Date,Clicks,Impressions,CTR,Average Position\n2026-12,410,9200,4.46%,11.2\n"),
        ("gsc_queries.csv", b"Query,Clicks,Impressions\nfort worth hotel,120,2400\n"),
        ("keyword_rankings.xlsx", _make_keyword_rankings_xlsx()),
        ("backlink_overview.csv", b"Total Backlinks,Referring Domains\n4400,241\n"),
        ("technical_audit.csv", b"Errors,Warnings,URL\n2,14,https://example.com/\n"),
        ("ai_visibility.csv", b"AI Visibility Score,Mentions,Measurement Date\n79,42,2026-12-27\n"),
    ]

    extracted = [extract_file(raw, name) for name, raw in files]
    assert len(extracted) == 7
    assert all(e["parsed"].get("status", "OK") == "OK" for e in extracted)

    # Smart checklist verifies all 5 required + 1 optional matched DONE
    checklist = evaluate_checklist(extracted)
    assert checklist["required_total"] == 5
    assert checklist["required_done"] == 5
    assert checklist["required_missing"] == 0
    assert checklist["optional_done"] == 1
    assert checklist["completion_pct"] == 100.0
    assert checklist["ready_for_report"] is True

    # Data merger prevents double-counting and flags conflicts
    merged = merge_metric_records(
        [
            {"metric": "organic_traffic", "period": "2026-12", "value": 8300, "source": "organic_traffic.csv"},
            {"metric": "organic_traffic", "period": "2026-12", "value": 8300, "source": "semrush.csv"},
        ]
    )
    assert merged["merged_count"] == 1
    assert len(merged["duplicates"]) == 1
    assert merged["has_conflicts"] is False

    # Consolidated payload -> API POST /api/report -> GET /api/report/{report_id}
    payload = {
        "meta": {
            "hotel_name": "E2E Sample Hotel",
            "program_period": "2026-01-01 to 2026-12-31",
            "baseline_date": "2026-01-01",
            "final_date": "2026-12-31",
            "ai_baseline_week": "2026-01-05",
            "ai_final_week": "2026-12-21",
        },
        "kpi_glance": {
            "organic_traffic_baseline": 7400,
            "organic_traffic_final": 8300,
            "ai_visibility_baseline": 62,
            "ai_visibility_final": 79,
        },
        "work_completed": {"pages_optimized": 14, "links_secured": 38},
    }
    status, created = handle_api_request("POST", "/api/report", payload)
    assert status == 200
    report_id = created["report_id"]
    assert created["report"]["metrics"]["organic_traffic"]["pct_change"] == 12.16
    assert created["report"]["metrics"]["work_completed_total"] == 52

    status, fetched = handle_api_request("GET", f"/api/report/{report_id}")
    assert status == 200
    assert fetched["report"]["report_metadata"]["client_name"] == "E2E Sample Hotel"
