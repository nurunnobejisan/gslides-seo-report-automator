"""AI Visibility analytics helpers (prompt-weighted visibility & percentage-point change)."""

from __future__ import annotations

from typing import Dict, List, Optional


def compute_weighted_visibility(rows: List[Dict[str, object]]) -> Optional[float]:
    """weighted_visibility = sum(prompt_count * visibility) / sum(prompt_count)."""
    total_prompts = 0.0
    weighted_sum = 0.0
    for row in rows:
        prompts = row.get("prompt_count")
        vis = row.get("visibility")
        if prompts is None or vis is None:
            continue
        p = float(prompts)
        v = float(vis)
        if p <= 0:
            continue
        weighted_sum += p * v
        total_prompts += p
    if total_prompts <= 0:
        return None
    return round(weighted_sum / total_prompts, 2)


def compute_percentage_point_change(
    baseline_pct: Optional[float],
    final_pct: Optional[float],
) -> Optional[float]:
    """Percentage-point change = final_pct - baseline_pct (e.g., 50 -> 20 = -30.0 pts)."""
    if baseline_pct is None or final_pct is None:
        return None
    return round(float(final_pct) - float(baseline_pct), 2)
