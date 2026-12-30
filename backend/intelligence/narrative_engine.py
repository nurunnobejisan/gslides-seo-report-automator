"""Deterministic, evidence-backed narrative engine (v4.2.0)."""

from __future__ import annotations

from typing import Any, Dict, List

from metrics import compute_change, format_signed_pct, format_signed_pts


def generate_narrative(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Generate headlines and interpretations strictly from verified calculations."""
    meta = payload.get("meta") if isinstance(payload.get("meta"), dict) else {}
    kpi = payload.get("kpi_glance") if isinstance(payload.get("kpi_glance"), dict) else {}
    client = str(meta.get("hotel_short") or meta.get("hotel_name") or "Client")

    traffic = compute_change(kpi.get("organic_traffic_baseline"), kpi.get("organic_traffic_final"))
    ai_vis = compute_change(
        kpi.get("ai_visibility_baseline"),
        kpi.get("ai_visibility_final"),
        is_percentage_points=True,
    )

    parts: List[str] = []
    if traffic.status == "OK":
        verb = "up" if traffic.direction == "up" else ("down" if traffic.direction == "down" else "flat")
        parts.append(f"est. organic traffic {verb} {format_signed_pct(traffic.pct_change, 1)}")
    if ai_vis.status == "OK":
        verb = "up" if ai_vis.direction == "up" else ("down" if ai_vis.direction == "down" else "flat")
        parts.append(f"AI visibility {verb} {format_signed_pts(ai_vis.diff, 0)}")

    headline = (
        f"{client}: " + " and ".join(parts) + " vs baseline"
        if parts
        else f"{client}: insufficient verified metrics for headline comparison"
    )

    shows: List[str] = []
    risks: List[str] = []
    if traffic.status == "OK":
        shows.append(
            f"Organic traffic moved from {traffic.baseline:,.0f} to {traffic.final:,.0f} "
            f"({format_signed_pct(traffic.pct_change, 1)})."
        )
        if traffic.direction == "down":
            risks.append("Organic traffic declined vs baseline; audit top losing landing pages.")
    if ai_vis.status == "OK":
        shows.append(
            f"AI visibility moved from {ai_vis.baseline:.0f}% to {ai_vis.final:.0f}% "
            f"({format_signed_pts(ai_vis.diff, 0)})."
        )
        if ai_vis.direction == "down":
            risks.append("AI visibility declined vs baseline; review prompt set parity and citations.")

    return {
        "headline": headline,
        "what_data_shows": shows,
        "risks": risks,
        "next_priorities": (
            risks
            if risks
            else ["Maintain top-performing content and monitor non-brand keyword rankings."]
        ),
    }
