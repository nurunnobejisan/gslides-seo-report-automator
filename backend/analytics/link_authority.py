"""Link Authority analytics helpers (reuses metrics.compute_change)."""

from __future__ import annotations

from typing import Dict, Optional

from backend.analytics.ai_visibility import compute_percentage_point_change
from metrics import compute_change


def compute_net_domain_growth(
    new_domains: Optional[int],
    lost_domains: Optional[int],
) -> Optional[int]:
    if new_domains is None or lost_domains is None:
        return None
    return int(new_domains) - int(lost_domains)


def summarize_link_authority(
    *,
    ref_domains_baseline: Optional[int],
    ref_domains_final: Optional[int],
    backlinks_baseline: Optional[int],
    backlinks_final: Optional[int],
    relevant_pct_baseline: Optional[float] = None,
    relevant_pct_final: Optional[float] = None,
) -> Dict[str, object]:
    return {
        "referring_domains": compute_change(ref_domains_baseline, ref_domains_final).__dict__,
        "backlinks": compute_change(backlinks_baseline, backlinks_final).__dict__,
        "relevant_share_pts_change": compute_percentage_point_change(
            relevant_pct_baseline, relevant_pct_final
        ),
    }
