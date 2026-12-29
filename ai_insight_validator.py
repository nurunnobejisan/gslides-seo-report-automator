"""AI insight grounding and directional consistency validator."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Dict, List

POSITIVE_TERMS = ("grew", "growth", "increased", "up", "improved", "gained")
NEGATIVE_TERMS = ("fell", "dropped", "declined", "down", "decreased", "lost")


@dataclass(frozen=True)
class InsightCheckResult:
    insight_id: str
    status: str  # "PASS", "FAIL", "REQUIRES_REVIEW"
    reason: str
    supporting_metrics: List[str]


def validate_insight(
    insight_id: str,
    text: str,
    supporting_metrics: List[str],
    metric_directions: Dict[str, str],
) -> Dict[str, object]:
    """Verify an AI-generated insight cites supporting metrics and matches direction."""
    if not supporting_metrics:
        return asdict(
            InsightCheckResult(
                insight_id=insight_id,
                status="FAIL",
                reason="Insight has no supporting metrics linked.",
                supporting_metrics=[],
            )
        )

    missing = [m for m in supporting_metrics if m not in metric_directions]
    if missing:
        return asdict(
            InsightCheckResult(
                insight_id=insight_id,
                status="REQUIRES_REVIEW",
                reason=f"Supporting metrics missing verified direction: {missing}",
                supporting_metrics=supporting_metrics,
            )
        )

    lowered = text.lower()
    claims_up = any(f" {w} " in f" {lowered} " for w in POSITIVE_TERMS)
    claims_down = any(f" {w} " in f" {lowered} " for w in NEGATIVE_TERMS)

    primary_dir = metric_directions[supporting_metrics[0]]
    if claims_up and not claims_down and primary_dir == "down":
        return asdict(
            InsightCheckResult(
                insight_id=insight_id,
                status="FAIL",
                reason=f"Insight claims growth/increase but primary metric '{supporting_metrics[0]}' is down.",
                supporting_metrics=supporting_metrics,
            )
        )
    if claims_down and not claims_up and primary_dir == "up":
        return asdict(
            InsightCheckResult(
                insight_id=insight_id,
                status="FAIL",
                reason=f"Insight claims decline/decrease but primary metric '{supporting_metrics[0]}' is up.",
                supporting_metrics=supporting_metrics,
            )
        )

    return asdict(
        InsightCheckResult(
            insight_id=insight_id,
            status="PASS",
            reason="Insight is grounded in supporting metrics and directionally consistent.",
            supporting_metrics=supporting_metrics,
        )
    )
