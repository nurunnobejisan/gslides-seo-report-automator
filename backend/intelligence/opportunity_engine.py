"""Deterministic SEO Opportunity Detection & Prioritization Engine (v3.3.0)."""

from __future__ import annotations

from typing import Any, Dict, List


def detect_opportunities(
    *,
    queries: List[Dict[str, Any]] | None = None,
    keywords: List[Dict[str, Any]] | None = None,
    traffic_pct_change: float | None = None,
    backlinks_pct_change: float | None = None,
) -> List[Dict[str, Any]]:
    """Return evidence-backed SEO opportunities with transparent priority levels."""
    opportunities: List[Dict[str, Any]] = []

    for q in (queries or []):
        imp = float(q.get("impressions") or 0)
        ctr = float(q.get("ctr") or 0)
        if imp >= 500 and ctr < 2.0:
            opportunities.append(
                {
                    "category": "CTR_OPTIMIZATION",
                    "priority": "HIGH",
                    "target": str(q.get("query", "")),
                    "evidence": f"{int(imp)} impressions with {ctr:.2f}% CTR",
                    "recommendation": "Test stronger title tag and meta description aligned to search intent.",
                }
            )

    for kw in (keywords or []):
        pos = float(kw.get("position") or 0)
        if 4 <= pos <= 15:
            opportunities.append(
                {
                    "category": "STRIKING_DISTANCE_KEYWORD",
                    "priority": "MEDIUM",
                    "target": str(kw.get("keyword", "")),
                    "evidence": f"Currently ranking at position {pos:.0f} (striking distance 4–15)",
                    "recommendation": "Add internal links and refresh on-page content to push into Top 3.",
                }
            )

    if traffic_pct_change is not None and traffic_pct_change <= -10.0:
        opportunities.append(
            {
                "category": "TRAFFIC_DECLINE_ANOMALY",
                "priority": "CRITICAL",
                "target": "organic_traffic",
                "evidence": f"Organic traffic changed {traffic_pct_change:+.1f}% vs baseline",
                "recommendation": "Audit top declining landing pages and non-brand ranking drops (root cause hypothesis only).",
            }
        )

    if backlinks_pct_change is not None and backlinks_pct_change <= -10.0:
        opportunities.append(
            {
                "category": "BACKLINK_DROP",
                "priority": "HIGH",
                "target": "backlinks",
                "evidence": f"Backlinks changed {backlinks_pct_change:+.1f}% vs baseline",
                "recommendation": "Inspect lost referring domains and reclaim broken high-authority links.",
            }
        )

    return opportunities
