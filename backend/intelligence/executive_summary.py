"""Executive summary builder combining narrative, opportunities, and validation."""

from __future__ import annotations

from typing import Any, Dict

from backend.intelligence.narrative_engine import generate_narrative
from backend.intelligence.opportunity_engine import detect_opportunities
from data_validator import validate_report_data
from metrics import compute_change


def build_executive_summary(payload: Dict[str, Any]) -> Dict[str, Any]:
    kpi = payload.get("kpi_glance") if isinstance(payload.get("kpi_glance"), dict) else {}
    traffic = compute_change(kpi.get("organic_traffic_baseline"), kpi.get("organic_traffic_final"))
    backlinks = compute_change(kpi.get("backlinks_baseline"), kpi.get("backlinks_final"))

    return {
        "narrative": generate_narrative(payload),
        "opportunities": detect_opportunities(
            traffic_pct_change=traffic.pct_change,
            backlinks_pct_change=backlinks.pct_change,
        ),
        "validation_state": validate_report_data(payload)["state"],
    }
