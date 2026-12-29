from backend.intelligence.insight_engine import generate_evidence_insights
from backend.metrics.metric_dictionary import export_dictionary, get_metric_definition
from backend.reporting.report_blueprint import export_blueprint
from backend.reporting.report_builder import build_report_ready_json


def test_metric_dictionary_and_blueprint():
    d = export_dictionary()
    assert len(d) >= 10
    assert get_metric_definition("organic_traffic").directionality == "higher_better"
    bp = export_blueprint()
    assert any(s["category"] == "executive_summary" and s["required"] for s in bp)


def test_evidence_insights_and_report_ready_json():
    payload = {
        "meta": {
            "hotel_name": "Reference Test Hotel",
            "program_period": "2026-01-01 to 2026-12-31",
            "baseline_date": "2026-01-01",
            "final_date": "2026-12-31",
            "ai_baseline_week": "2026-01-05",
            "ai_final_week": "2026-12-21",
        },
        "kpi_glance": {
            "organic_revenue_baseline": 38100,
            "organic_revenue_final": 44200,
            "organic_traffic_baseline": 7400,
            "organic_traffic_final": 8300,
            "ai_visibility_baseline": 62,
            "ai_visibility_final": 79,
        },
        "work_completed": {"pages": 12, "links": 8},
    }
    insights = generate_evidence_insights(payload)
    assert len(insights) == 2
    assert insights[0]["direction"] == "up"
    assert insights[1]["direction"] == "up"

    report = build_report_ready_json(payload)
    assert report["report_metadata"]["schema_version"] == "2.3.0"
    assert report["metrics"]["work_completed_total"] == 20
    assert report["validation_summary"]["can_generate"] is True
    assert len(report["slide_data"]) >= 12
