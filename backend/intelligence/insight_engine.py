"""Evidence-based insight generator (never invents unsupported causal claims)."""

from __future__ import annotations

from typing import Dict, List

from metrics import compute_change, format_signed_pct, format_signed_pts


def generate_evidence_insights(payload: Dict[str, object]) -> List[Dict[str, object]]:
    """Produce deterministic, source-referenced insight objects from validated metrics."""
    kpi = payload.get("kpi_glance") if isinstance(payload.get("kpi_glance"), dict) else {}
    meta = payload.get("meta") if isinstance(payload.get("meta"), dict) else {}
    period = str(meta.get("program_period") or "")
    insights: List[Dict[str, object]] = []

    traffic = compute_change(kpi.get("organic_traffic_baseline"), kpi.get("organic_traffic_final"))
    if traffic.status == "OK":
        insights.append(
            {
                "title": "Estimated Organic Traffic Performance",
                "summary": (
                    f"Est. organic traffic moved from {traffic.baseline:,.0f} to "
                    f"{traffic.final:,.0f} ({format_signed_pct(traffic.pct_change, decimals=1)})."
                ),
                "insight_type": "calculated_trend",
                "supporting_metrics": ["organic_traffic"],
                "source_references": ["SEMrush Organic Research"],
                "comparison_period": period,
                "direction": traffic.direction,
                "confidence": "HIGH",
                "limitations": ["SEMrush traffic is an estimate, not exact GA4 sessions."],
                "recommendation": (
                    "Maintain high-performing pages and expand non-brand topic coverage."
                    if traffic.direction == "up"
                    else "Audit declining landing pages and non-brand ranking drops."
                ),
            }
        )

    ai_vis = compute_change(
        kpi.get("ai_visibility_baseline"),
        kpi.get("ai_visibility_final"),
        is_percentage_points=True,
    )
    if ai_vis.status == "OK":
        insights.append(
            {
                "title": "AI Visibility Performance",
                "summary": (
                    f"AI visibility moved from {ai_vis.baseline:.0f}% to {ai_vis.final:.0f}% "
                    f"({format_signed_pts(ai_vis.diff, decimals=0)})."
                ),
                "insight_type": "calculated_trend",
                "supporting_metrics": ["ai_visibility"],
                "source_references": ["Visibility Suite"],
                "comparison_period": period,
                "direction": ai_vis.direction,
                "confidence": "HIGH",
                "limitations": ["Valid only if baseline and final prompt sets match."],
                "recommendation": "Reinforce cited FAQ/entity content on weaker AI platforms.",
            }
        )

    return insights
