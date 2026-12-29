from backend.ingestion.extraction_engine import extract_file
from backend.ingestion.file_requirements import evaluate_checklist, export_requirements


def test_requirements_registry_and_completion_pct():
    reqs = export_requirements()
    assert len(reqs) >= 9
    required_count = sum(1 for r in reqs if r["required"])
    assert required_count == 5

    empty = evaluate_checklist([])
    assert empty["required_total"] == 5
    assert empty["required_missing"] == 5
    assert empty["completion_pct"] == 0.0
    assert empty["ready_for_report"] is False

    # Upload 1 matching required file with real header -> 1/5 = 20%
    csv_traffic = b"Date,Organic Sessions,Organic Users\n2026-12-01,8300,6100\n"
    ext = extract_file(csv_traffic, "organic_traffic.csv")
    res = evaluate_checklist([ext])
    assert res["required_done"] == 1
    assert res["completion_pct"] == 20.0
    assert res["ready_for_report"] is False


def test_optional_file_does_not_lower_required_percentage():
    csv_ai = b"AI Visibility Score,Mentions,Measurement Date\n79,42,2026-12-27\n"
    ext = extract_file(csv_ai, "ai_visibility.csv")
    res = evaluate_checklist([ext])
    assert res["optional_done"] == 1
    assert res["completion_pct"] == 0.0
    assert res["required_total"] == 5
