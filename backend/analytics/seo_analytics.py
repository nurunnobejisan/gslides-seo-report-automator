"""Deterministic SEO Analytics & Historical Comparison helpers (v3.2.0)."""

from __future__ import annotations

from typing import Dict, List, Optional

from metrics import compute_change


def compute_ctr(clicks: Optional[float], impressions: Optional[float]) -> Optional[float]:
    """CTR = (clicks / impressions) * 100. Returns None when missing or impressions == 0."""
    if clicks is None or impressions is None or impressions <= 0:
        return None
    return round((float(clicks) / float(impressions)) * 100.0, 2)


def compute_weighted_average_position(rows: List[Dict[str, float]]) -> Optional[float]:
    """Compute impression-weighted average search position across query/page rows."""
    total_impressions = 0.0
    weighted_sum = 0.0
    for row in rows:
        pos = row.get("position")
        imp = row.get("impressions")
        if pos is None or imp is None or imp <= 0:
            continue
        weighted_sum += float(pos) * float(imp)
        total_impressions += float(imp)
    if total_impressions <= 0:
        return None
    return round(weighted_sum / total_impressions, 2)


def compare_periods(baseline: Dict[str, Optional[float]], final: Dict[str, Optional[float]]) -> Dict[str, Dict[str, object]]:
    """Compare baseline and final KPI dictionaries using canonical metrics.compute_change."""
    keys = sorted(set(baseline.keys()) | set(final.keys()))
    return {
        k: compute_change(baseline.get(k), final.get(k)).__dict__
        for k in keys
    }
