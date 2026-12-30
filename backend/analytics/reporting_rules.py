"""Canonical Hospitality SEO & AI Visibility Reporting Rules (v5.11.0).

Single source of truth encoding strict calculation, comparison-window,
terminology, and pre-flight validation standards for all sheets, PPTX decks,
and Google Slides API payloads.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Sequence

REPORTING_RULES: Dict[str, Any] = {
    "version": "5.11.0",
    "reporting_window": "December-to-December (or 3-month quarterly: month 1 Baseline vs month 3 Final)",
    "prompt_update_reference_date": "November 20",
    "neutral_band_seo_pct": 5.0,
    "neutral_band_ai_pts": 2.0,
    "terminology": {
        "forbidden_next_to_url": "Independent",
        "replacement": "Vanity",
        "examples": ["Vanity URL", "Vanity Link"],
    },
    "slide_2_rules": {
        "avg_monthly_organic_revenue_baseline": "Extract from AML slide 'Updated SEO Production Number from Brand.com'.",
        "organic_traffic": "Combine Mobile + Desktop for Baseline and Final; compute exact Final - Baseline and % change.",
        "ranking_keywords_top10": "Count Top 10 from provided keyword list (do NOT add Mobile separately).",
        "tracked_keywords_top10": "Count tracked keywords in Top 10 (e.g. out of 6) from SEMrush; missing baseline = 'n/a' or '–'.",
        "referring_domains_and_backlinks": "Exact Final - Baseline difference and % change.",
    },
    "ai_and_comp_rules": {
        "ai_visibility_dates": "First recorded date = Baseline; last recorded date = Final.",
        "share_of_voice_view": "Use '1 of 5' ranking view; highlight highest gain and highest drop.",
        "comp_set_traffic": "Sum the 3 competitors separately for Baseline vs Final.",
        "branded_vs_non_branded": "Numerical difference only; prioritize curated sheet over SEMrush 'exclude all brand' filter.",
        "top_ai_concept": "Display highest-performing concept + score + Final month name.",
    },
    "quarterly_and_slide_8_rules": {
        "keyword_urls": "Include exact ranking landing page URL for every tracked keyword.",
        "overview_consistency": "If Baseline is from SEMrush Overview, Final must also be from Overview.",
        "slr_keywords": "If SLR keyword was absent in Baseline, label baseline as 'New'.",
        "slide_8_source": "Pull Referring Domains, Backlinks, and Authority Score from SEMrush curated relevant-domains list.",
        "competitor_traffic_slide_8": "Extract 3 competitors' traffic from SEMrush (NOT AI Visibility).",
    },
}

_INDEPENDENT_URL_RE = re.compile(
    r"\bIndependent(\s+(?:URL|Link|Domain|Site|Property))\b",
    re.IGNORECASE,
)


def sanitize_vanity_terminology(text: str) -> str:
    """Replace 'Independent URL/Link/Domain/Site/Property' with 'Vanity ...'."""
    if not text:
        return ""
    return _INDEPENDENT_URL_RE.sub(lambda m: f"Vanity{m.group(1)}", text)


def format_deck_title(
    property_name: str,
    prefix: str = "Final SEO & AI Visibility Analysis",
) -> str:
    """Return canonical deck title: 'Final SEO & AI Visibility Analysis - <Property Name>'."""
    clean = sanitize_vanity_terminology((property_name or "").strip())
    clean = re.sub(r"\s+", " ", clean)
    return f"{prefix} - {clean}" if clean else prefix


def compute_delta(baseline: Optional[float], final: Optional[float]) -> Dict[str, Any]:
    """Compute exact absolute delta and percentage change without fabricating."""
    if baseline is None or final is None:
        return {"baseline": baseline, "final": final, "diff": None, "pct": None}
    diff = final - baseline
    pct = (diff / baseline * 100.0) if baseline != 0 else None
    return {"baseline": baseline, "final": final, "diff": diff, "pct": pct}


def compute_combined_traffic(
    desktop_baseline: Optional[float],
    mobile_baseline: Optional[float],
    desktop_final: Optional[float],
    mobile_final: Optional[float],
) -> Dict[str, Any]:
    """Combine Desktop + Mobile organic traffic for both Baseline and Final."""
    if None in (desktop_baseline, mobile_baseline, desktop_final, mobile_final):
        missing = [
            name
            for name, val in (
                ("desktop_baseline", desktop_baseline),
                ("mobile_baseline", mobile_baseline),
                ("desktop_final", desktop_final),
                ("mobile_final", mobile_final),
            )
            if val is None
        ]
        return {"combined": None, "missing": missing}
    base_total = float(desktop_baseline) + float(mobile_baseline)
    final_total = float(desktop_final) + float(mobile_final)
    res = compute_delta(base_total, final_total)
    res["missing"] = []
    return res


def compute_comp_set_traffic(
    competitor_baselines: Sequence[Optional[float]],
    competitor_finals: Sequence[Optional[float]],
) -> Dict[str, Any]:
    """Sum the 3 competitors' organic traffic separately for Baseline and Final."""
    base_vals = [float(v) for v in competitor_baselines if isinstance(v, (int, float))]
    final_vals = [float(v) for v in competitor_finals if isinstance(v, (int, float))]
    if not base_vals or not final_vals:
        return {"baseline_sum": None, "final_sum": None, "diff": None, "pct": None}
    base_sum = sum(base_vals)
    final_sum = sum(final_vals)
    out = compute_delta(base_sum, final_sum)
    out["baseline_sum"] = base_sum
    out["final_sum"] = final_sum
    out["competitor_count"] = max(len(base_vals), len(final_vals))
    return out


def find_sov_extremes(competitors: Sequence[Dict[str, Any]]) -> Dict[str, Optional[Dict[str, Any]]]:
    """Return the competitor with the highest SoV gain and highest SoV drop."""
    with_delta = [
        c for c in competitors
        if isinstance(c, dict) and isinstance(c.get("sov_delta_pts"), (int, float))
    ]
    if not with_delta:
        return {"highest_gain": None, "highest_drop": None}
    highest_gain = max(with_delta, key=lambda c: c["sov_delta_pts"])
    highest_drop = min(with_delta, key=lambda c: c["sov_delta_pts"])
    return {
        "highest_gain": highest_gain if highest_gain["sov_delta_pts"] > 0 else None,
        "highest_drop": highest_drop if highest_drop["sov_delta_pts"] < 0 else None,
    }


def label_slr_baseline(prev_pos: Any) -> Any:
    """Label absent SLR keyword baselines as 'New'."""
    if prev_pos is None or prev_pos == "" or prev_pos == 0 or prev_pos == "–":
        return "New"
    return prev_pos


def preflight_check(extracted: Dict[str, Any]) -> Dict[str, Any]:
    """Verify required slots are present and return explicit missing flags."""
    required_slots = {
        "trend": "Organic Traffic Trend (SEMrush Overview)",
        "pos": "US Organic Keyword Positions (SEMrush)",
        "bl": "Referring Domains & Backlinks (SEMrush)",
        "gsc": "Google Search Console Performance",
        "audit": "Technical Site Audit PDF",
        "vs_mhtml": "AI Visibility Suite (.mhtml)",
    }
    present: List[str] = []
    missing: List[Dict[str, str]] = []
    for slot, label in required_slots.items():
        if extracted.get(slot):
            present.append(slot)
        else:
            missing.append({"slot": slot, "label": label})
    return {
        "ready": len(missing) == 0,
        "present_count": len(present),
        "missing_count": len(missing),
        "present": present,
        "missing": missing,
    }
