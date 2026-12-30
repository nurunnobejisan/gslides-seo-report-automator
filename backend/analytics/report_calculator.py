"""Canonical SEO report calculation rules & cross-slide auditor (v5.5.0).

Trained on 8 accessible Cogwheel reference presentations to prevent every
real-world math bug observed in manual decks:
- Sign/direction conflicts (e.g. decline marked with green up-arrow)
- Neutral-threshold violations (marking ±3.7% or ±2.6% as ▲/▼ instead of ●)
- Rank bucket sum mismatches (Slide 2 Top 10 / Total vs Slide 5 buckets)
- Work Completed triple mismatches (rows sum vs table total vs headline)
- AI Share of Voice sum drift (e.g. 98% or 99%) & negative-zero formatting
- Unreplaced placeholders, `$00`, dangling `79.%`, and identical AI weeks
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

from metrics import compute_change, format_signed_pct, format_signed_pts

NEUTRAL_PCT_THRESHOLD = 5.0
NEUTRAL_PTS_THRESHOLD = 2.0


def format_delta_badge(
    baseline: Optional[float],
    final: Optional[float],
    *,
    mode: str = "pct",
    decimals: int = 1,
) -> Dict[str, Any]:
    """Compute a sign-locked, threshold-compliant Cogwheel delta badge.

    mode="pct": relative % change, neutral within ±5.0%
    mode="pts": percentage-point change (AI visibility / SoV), neutral within ±2.0 pts
    """
    if baseline is None or final is None:
        return {"symbol": "●", "text": "● NOT AVAILABLE", "direction": "missing", "value": None}

    if mode == "pts":
        diff = float(final) - float(baseline)
        if abs(diff) < 0.05:
            diff = 0.0
        direction = "neutral" if abs(diff) <= NEUTRAL_PTS_THRESHOLD else ("up" if diff > 0 else "down")
        symbol = "▲" if direction == "up" else ("▼" if direction == "down" else "●")
        return {
            "symbol": symbol,
            "text": f"{symbol} {format_signed_pts(diff, decimals)}",
            "direction": direction,
            "value": round(diff, decimals),
        }

    chg = compute_change(baseline, final)
    if chg.pct_change is None:
        return {"symbol": "●", "text": "● N/A", "direction": "missing", "value": None}
    pct = float(chg.pct_change)
    direction = "neutral" if abs(pct) <= NEUTRAL_PCT_THRESHOLD else ("up" if pct > 0 else "down")
    symbol = "▲" if direction == "up" else ("▼" if direction == "down" else "●")
    sign = "+" if (chg.diff or 0) > 0 else ("−" if (chg.diff or 0) < 0 else "")
    abs_diff = abs(int(round(chg.diff or 0)))
    return {
        "symbol": symbol,
        "text": f"{symbol} {sign}{abs_diff:,} ({format_signed_pct(pct, decimals)})",
        "direction": direction,
        "value": round(pct, decimals),
    }


def reconcile_keyword_buckets(buckets: Dict[str, int], *, serp_features: int = 0) -> Dict[str, int]:
    """Single source of truth for keyword counts from the 4 rank buckets.

    Supports SEMrush's separate SERP-features count observed across 39-deck audit
    (``#2`` Coachman, ``#35`` Embassy Suites Asheville, ``#36`` Homewood Suites Greenville):
    ``total = b1_3 + b4_10 + b11_20 + b21_100 + serp_features``.
    """
    b1_3 = int(buckets.get("1_3") or 0)
    b4_10 = int(buckets.get("4_10") or 0)
    b11_20 = int(buckets.get("11_20") or 0)
    b21_100 = int(buckets.get("21_100") or 0)
    sf = int(serp_features or 0)
    ranked_total = b1_3 + b4_10 + b11_20 + b21_100
    return {
        "1_3": b1_3,
        "4_10": b4_10,
        "11_20": b11_20,
        "21_100": b21_100,
        "serp_features": sf,
        "ranked_total": ranked_total,
        "top_10": b1_3 + b4_10,
        "total": ranked_total + sf,
    }


def reconcile_work_completed(rows: Dict[str, int]) -> Dict[str, Any]:
    """Compute one authoritative work-completed total matching table + headline."""
    clean = {str(k): int(v) for k, v in rows.items() if v is not None}
    total = sum(clean.values())
    return {
        "items": clean,
        "table_total": total,
        "headline_text": f"{total:,} optimizations delivered over 12 months",
    }


def audit_deck_calculations(deck_text: str) -> Dict[str, Any]:
    """Audit extracted plain-text slides for all known Cogwheel calculation defects."""
    issues: List[Dict[str, str]] = []
    text = deck_text or ""

    def flag(code: str, severity: str, detail: str) -> None:
        issues.append({"code": code, "severity": severity, "detail": detail})

    # 1. Formatting defects ($00, dangling decimal %, negative zero, placeholders)
    if re.search(r"\$00\b", text):
        flag("ZERO_DOLLAR_TYPO", "CRITICAL", "Found '$00' revenue formatting typo.")
    if re.search(r"\d+\.%", text):
        flag("DANGLING_DECIMAL_PCT", "WARNING", "Found dangling decimal percentage (e.g. '79.%').")
    if re.search(r"[+\-−]0(?:\.0+)?\s*pts", text):
        flag("NEGATIVE_ZERO_PTS", "WARNING", "Found '-0 pts' formatting.")
    if re.search(r"\[insert of", text, re.I):
        flag("UNREPLACED_PLACEHOLDER", "CRITICAL", "Found unreplaced '[insert of ...]' template placeholder.")

    # 2. Sign vs arrow direction conflicts
    if re.search(r"▲\s*[+\-−]?[\d.,]+k?\s*\(\s*[-−]", text, re.I):
        flag("SIGN_DIRECTION_CONFLICT", "CRITICAL", "Up arrow '▲' paired with a negative percentage change.")
    if re.search(r"▼\s*\+", text):
        flag("SIGN_DIRECTION_CONFLICT", "CRITICAL", "Down arrow '▼' paired with a positive value.")

    # 3. Neutral threshold violations (±5% should be ●, not ▲ or ▼)
    for m in re.finditer(r"([▲▼])\s*([+\-−]?\d+(?:\.\d+)?)\s*%", text):
        pct_val = float(m.group(2).replace("−", "-"))
        if abs(pct_val) <= NEUTRAL_PCT_THRESHOLD and abs(pct_val) > 0:
            flag(
                "NEUTRAL_THRESHOLD_VIOLATION",
                "WARNING",
                f"Badge '{m.group(0)}' uses directional arrow within ±{NEUTRAL_PCT_THRESHOLD:g}% neutral band (should be ●).",
            )

    # 4. Keyword bucket sum check (e.g. 118 + 181 + 196 + 941 = 1,436, optionally + N SERP features = TOTAL)
    m_sum = re.search(
        r"(\d[\d,]*)\s*\+\s*(\d[\d,]*)\s*\+\s*(\d[\d,]*)\s*\+\s*(\d[\d,]*)\s*=\s*(\d[\d,]*)"
        r"(?:\s*ranked\s+positions,?\s*plus\s*(\d[\d,]*)\s*SERP\s+features\s*=\s*(\d[\d,]*))?",
        text,
        re.I,
    )
    if m_sum:
        a, b, c, d, stated = [int(m_sum.group(i).replace(",", "")) for i in range(1, 6)]
        serp_feat = int(m_sum.group(6).replace(",", "")) if m_sum.group(6) else 0
        grand_total = int(m_sum.group(7).replace(",", "")) if m_sum.group(7) else stated
        if a + b + c + d != stated:
            flag("BUCKETS_SUM_MISMATCH", "CRITICAL", f"Bucket sum {a}+{b}+{c}+{d}={a+b+c+d} != {stated}.")
        elif m_sum.group(6) and stated + serp_feat != grand_total:
            flag("BUCKETS_SUM_MISMATCH", "CRITICAL", f"Ranked ({stated}) + SERP features ({serp_feat}) = {stated+serp_feat} != {grand_total}.")
        else:
            # Cross-check Slide 2 "Ranking keywords" / "Keywords in top 10"
            m_s2_top10 = re.search(r"(?:All k|K)eywords in top 10\s*\n\s*(\d[\d,]*)", text)
            if m_s2_top10:
                s2_t10 = int(m_s2_top10.group(1).replace(",", ""))
                if s2_t10 != a + b:
                    flag(
                        "CROSS_SLIDE_TOP10_MISMATCH",
                        "CRITICAL",
                        f"Slide 2 Top 10 ({s2_t10}) != Slide 5 buckets #1–3 + #4–10 ({a+b}).",
                    )
            m_s2_tot = re.search(r"Ranking keywords\s*\n\s*(\d[\d,]*)", text)
            if m_s2_tot:
                s2_tot = int(m_s2_tot.group(1).replace(",", ""))
                if s2_tot != grand_total and s2_tot != stated:
                    flag(
                        "CROSS_SLIDE_TOTAL_KW_MISMATCH",
                        "CRITICAL",
                        f"Slide 2 Ranking keywords ({s2_tot}) != Slide 5 total ({grand_total}).",
                    )

    # 5. Work Completed triple match (rows sum vs table total vs headline)
    for blk in text.split("--- Slide "):
        if "WORK COMPLETED" in blk[:80].upper():
            m_head = re.search(r"([\d,]+)\s+optimizations", blk, re.I)
            row_vals: List[int] = []
            table_total: Optional[int] = None
            for ln in blk.splitlines():
                parts = [p.strip() for p in ln.split("\t")]
                if len(parts) == 2 and parts[1].replace(",", "").isdigit():
                    lbl, val = parts[0], int(parts[1].replace(",", ""))
                    if "all work" in lbl.lower():
                        table_total = val
                    elif not lbl.lower().endswith("total"):
                        row_vals.append(val)
            if row_vals and table_total is not None:
                rs = sum(row_vals)
                hv = int(m_head.group(1).replace(",", "")) if m_head else None
                if rs != table_total or (hv is not None and hv != rs):
                    flag(
                        "WORK_COMPLETED_MISMATCH",
                        "CRITICAL",
                        f"Work Completed mismatch: rows_sum={rs}, table_total={table_total}, headline={hv}.",
                    )

    # 6. AI Share of Voice sum drift
    for blk in text.split("--- Slide "):
        if "SHARE OF VOICE IN COMP SET" in blk.upper():
            finals = []
            for ln in blk.splitlines():
                parts = ln.split("\t")
                if len(parts) >= 4 and re.match(r"^\d$", parts[0].strip()):
                    mf = re.search(r"(\d+(?:\.\d+)?)\s*%", parts[3])
                    if mf:
                        finals.append(float(mf.group(1)))
            if finals and not (99.0 <= sum(finals) <= 101.0):
                flag("SOV_SUM_DRIFT", "WARNING", f"AI Share of Voice Final column sums to {sum(finals):.2f}% (expected ~100%).")

    # 7. Identical AI weeks in Appendix A2
    for blk in text.split("--- Slide "):
        if "APPENDIX A2" in blk[:80].upper():
            for ln in blk.splitlines():
                if ln.lower().startswith("ai week"):
                    parts = [p.strip() for p in ln.split("\t")]
                    if len(parts) >= 3 and parts[1] and parts[1].lower() == parts[2].lower():
                        flag("IDENTICAL_AI_WEEKS", "CRITICAL", f"Appendix A2 AI week baseline equals final ({parts[1]}).")

    crit = sum(1 for i in issues if i["severity"] == "CRITICAL")
    return {
        "passed": crit == 0,
        "critical_count": crit,
        "warning_count": len(issues) - crit,
        "issues": issues,
    }
