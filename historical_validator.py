"""Historical data consistency checker (flags anomalies for review without auto-rejecting)."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Dict, List


@dataclass(frozen=True)
class HistoricalIssue:
    issue_id: str
    period: str
    severity: str  # "WARNING", "REQUIRES_REVIEW"
    message: str


def validate_historical_series(
    series: List[Dict[str, object]],
    *,
    unusual_change_pct: float = 50.0,
) -> Dict[str, object]:
    """Check a time-ordered list of {'period': 'YYYY-MM', 'value': float} records."""
    issues: List[HistoricalIssue] = []
    seen_periods = set()

    prev_val = None
    for row in series:
        period = str(row.get("period", "")).strip()
        val = row.get("value")

        if period in seen_periods:
            issues.append(
                HistoricalIssue(
                    issue_id="DUPLICATE_PERIOD",
                    period=period,
                    severity="WARNING",
                    message=f"Duplicate historical record found for period '{period}'.",
                )
            )
        seen_periods.add(period)

        if isinstance(val, (int, float)) and prev_val is not None and prev_val != 0:
            pct = ((val - prev_val) / abs(prev_val)) * 100.0
            if abs(pct) >= unusual_change_pct:
                issues.append(
                    HistoricalIssue(
                        issue_id="UNUSUAL_MOVEMENT",
                        period=period,
                        severity="REQUIRES_REVIEW",
                        message=(
                            f"Period '{period}' changed {pct:+.1f}% vs prior period "
                            f"(threshold ±{unusual_change_pct:.0f}%). Review before publishing."
                        ),
                    )
                )
        if isinstance(val, (int, float)):
            prev_val = float(val)

    return {
        "records_checked": len(series),
        "issues_count": len(issues),
        "issues": [asdict(i) for i in issues],
    }
