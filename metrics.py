"""Single source of truth calculation engine for SEO & AI Visibility reports.

All numerical deltas, percentages, sums, direction indicators, and formatted
strings must come from this module so headlines, KPI cards, badges, and tables
never diverge.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Union

Number = Union[int, float]


@dataclass(frozen=True)
class ChangeMetric:
    baseline: Optional[float]
    final: Optional[float]
    diff: Optional[float]
    pct_change: Optional[float]
    direction: str  # "up", "down", "neutral", "not_available"
    symbol: str     # "▲", "▼", "●", "—"
    status: str     # "OK", "NOT_AVAILABLE", "DIVISION_BY_ZERO", "INVALID_INPUT"


def _to_float(value: object) -> Optional[float]:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        cleaned = value.strip().replace(",", "").replace("$", "").replace("%", "")
        if not cleaned:
            return None
        try:
            return float(cleaned)
        except ValueError:
            return None
    return None


def compute_change(
    baseline: object,
    final: object,
    *,
    neutral_threshold_pct: float = 5.0,
    is_percentage_points: bool = False,
    neutral_threshold_pts: float = 2.0,
) -> ChangeMetric:
    """Compute baseline -> final change with strict missing-data and div-by-zero handling.

    Formula:
      diff = final - baseline
      pct_change = ((final - baseline) / baseline) * 100  (unless is_percentage_points=True)
    """
    b = _to_float(baseline)
    f = _to_float(final)

    if b is None or f is None:
        return ChangeMetric(
            baseline=b,
            final=f,
            diff=None,
            pct_change=None,
            direction="not_available",
            symbol="—",
            status="NOT_AVAILABLE",
        )

    diff = f - b

    if is_percentage_points:
        threshold = neutral_threshold_pts
        metric_val = diff
        pct_change = diff
        status = "OK"
    elif b == 0:
        return ChangeMetric(
            baseline=b,
            final=f,
            diff=diff,
            pct_change=None,
            direction="up" if diff > 0 else ("down" if diff < 0 else "neutral"),
            symbol="▲" if diff > 0 else ("▼" if diff < 0 else "●"),
            status="DIVISION_BY_ZERO",
        )
    else:
        pct_change = (diff / abs(b)) * 100.0
        threshold = neutral_threshold_pct
        metric_val = pct_change
        status = "OK"

    if abs(metric_val) <= threshold:
        direction = "neutral"
        symbol = "●"
    elif metric_val > 0:
        direction = "up"
        symbol = "▲"
    else:
        direction = "down"
        symbol = "▼"

    return ChangeMetric(
        baseline=b,
        final=f,
        diff=round(diff, 4),
        pct_change=round(pct_change, 2),
        direction=direction,
        symbol=symbol,
        status=status,
    )


def sum_work_completed(work_completed: Dict[str, object]) -> int:
    """Return exact integer sum of all numeric work completed categories."""
    total = 0
    for value in work_completed.values():
        num = _to_float(value)
        if num is not None:
            total += int(round(num))
    return total


def check_share_of_voice_totals(
    rows: Sequence[Dict[str, object]],
    *,
    tolerance_pct: float = 0.5,
) -> Dict[str, object]:
    """Validate baseline and final Share of Voice column totals without altering values."""
    baseline_vals: List[float] = []
    final_vals: List[float] = []

    for row in rows:
        b = _to_float(row.get("baseline_pct"))
        f = _to_float(row.get("final_pct"))
        if b is not None:
            baseline_vals.append(b)
        if f is not None:
            final_vals.append(f)

    b_sum = round(sum(baseline_vals), 2) if baseline_vals else None
    f_sum = round(sum(final_vals), 2) if final_vals else None

    return {
        "baseline_sum": b_sum,
        "final_sum": f_sum,
        "baseline_ok": b_sum is not None and abs(b_sum - 100.0) <= tolerance_pct,
        "final_ok": f_sum is not None and abs(f_sum - 100.0) <= tolerance_pct,
        "tolerance_pct": tolerance_pct,
    }


def format_signed_pct(value: Optional[float], decimals: int = 1) -> str:
    """Format a percentage with explicit sign and zero-sign normalization (never '-0%')."""
    if value is None:
        return "NOT AVAILABLE"
    rounded = round(value, decimals)
    if rounded == 0:
        return f"0.{ '0' * decimals }%" if decimals > 0 else "0%"
    sign = "+" if rounded > 0 else "−"
    return f"{sign}{abs(rounded):.{decimals}f}%"


def format_signed_pts(value: Optional[float], decimals: int = 0) -> str:
    """Format percentage points cleanly, preventing '-0 pts'."""
    if value is None:
        return "NOT AVAILABLE"
    rounded = round(value, decimals)
    if rounded == 0:
        return "0 pts"
    sign = "+" if rounded > 0 else "−"
    return f"{sign}{abs(rounded):.{decimals}f} pts"


def format_compact_number(value: Optional[float]) -> str:
    """Format numbers >= 1000 as '14.5K' and smaller numbers with commas."""
    if value is None:
        return "NOT AVAILABLE"
    if abs(value) >= 1000:
        return f"{value / 1000.0:.1f}K"
    if float(value).is_integer():
        return f"{int(value):,}"
    return f"{value:,.1f}"


def format_currency_compact(value: Optional[float]) -> str:
    """Format currency cleanly, refusing to turn None into '$0'."""
    if value is None:
        return "NOT AVAILABLE"
    if abs(value) >= 1000:
        return f"${value / 1000.0:.1f}K"
    return f"${value:,.0f}"
