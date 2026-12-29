"""Report-ready JSON builder matching the stable v2.3.0 output schema."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Dict

from backend.intelligence.insight_engine import generate_evidence_insights
from backend.reporting.report_blueprint import export_blueprint
from data_validator import validate_report_data
from metrics import compute_change, sum_work_completed


def build_report_ready_json(payload: Dict[str, object]) -> Dict[str, object]:
    """Transform client input into a versioned, slide-ready JSON contract."""
    meta = payload.get("meta") if isinstance(payload.get("meta"), dict) else {}
    kpi = payload.get("kpi_glance") if isinstance(payload.get("kpi_glance"), dict) else {}
    work = payload.get("work_completed") if isinstance(payload.get("work_completed"), dict) else {}

    validation = validate_report_data(payload)
    insights = generate_evidence_insights(payload)

    metrics = {
        "organic_revenue": compute_change(
            kpi.get("organic_revenue_baseline"), kpi.get("organic_revenue_final")
        ).__dict__,
        "organic_traffic": compute_change(
            kpi.get("organic_traffic_baseline"), kpi.get("organic_traffic_final")
        ).__dict__,
        "ranking_keywords": compute_change(
            kpi.get("ranking_keywords_baseline"), kpi.get("ranking_keywords_final")
        ).__dict__,
        "top10_keywords": compute_change(
            kpi.get("top10_keywords_baseline"), kpi.get("top10_keywords_final")
        ).__dict__,
        "referring_domains": compute_change(
            kpi.get("referring_domains_baseline"), kpi.get("referring_domains_final")
        ).__dict__,
        "backlinks": compute_change(
            kpi.get("backlinks_baseline"), kpi.get("backlinks_final")
        ).__dict__,
        "ai_visibility": compute_change(
            kpi.get("ai_visibility_baseline"),
            kpi.get("ai_visibility_final"),
            is_percentage_points=True,
        ).__dict__,
        "work_completed_total": sum_work_completed(work),
    }

    return {
        "report_metadata": {
            "client_name": str(meta.get("hotel_name") or ""),
            "reporting_period": str(meta.get("program_period") or ""),
            "baseline_date": str(meta.get("baseline_date") or ""),
            "final_date": str(meta.get("final_date") or ""),
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "schema_version": "2.3.0",
        },
        "executive_summary": {
            "headline": str(kpi.get("headline") or ""),
            "biggest_gains": str(kpi.get("biggest_gains") or ""),
            "still_below_target": str(kpi.get("still_below_target") or ""),
        },
        "metrics": metrics,
        "ai_visibility": {
            "share_of_voice": payload.get("ai_share_of_voice", []),
        },
        "insights": insights,
        "recommendations": [i["recommendation"] for i in insights if i.get("recommendation")],
        "completed_work": work,
        "validation_summary": validation,
        "slide_data": export_blueprint(),
    }
