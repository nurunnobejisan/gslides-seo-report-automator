"""Live source verification layer for SEO & AI Visibility metrics."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Dict, List, Optional


@dataclass(frozen=True)
class SourceVerificationResult:
    metric_name: str
    reported_value: object
    source_value: object
    original_source: str
    source_reference: str
    reporting_date: str
    collection_date: str
    metric_definition: str
    reporting_period: str
    status: str  # "VERIFIED", "SOURCE_CONFLICT", "MISSING_SOURCE", "AI_UNVERIFIED"
    message: str


def verify_metric_against_source(
    metric_name: str,
    reported_value: object,
    *,
    source_record: Optional[Dict[str, object]] = None,
    data_class: str = "VERIFIED DATA",
) -> SourceVerificationResult:
    """Compare a reported metric against its authoritative source record."""
    now_iso = datetime.now(timezone.utc).date().isoformat()

    if data_class == "AI-GENERATED INTERPRETATIONS":
        return SourceVerificationResult(
            metric_name=metric_name,
            reported_value=reported_value,
            source_value=None,
            original_source="AI",
            source_reference="",
            reporting_date="",
            collection_date=now_iso,
            metric_definition="",
            reporting_period="",
            status="AI_UNVERIFIED",
            message="AI-generated values cannot be treated as verified source data.",
        )

    if not source_record or not source_record.get("original_source"):
        return SourceVerificationResult(
            metric_name=metric_name,
            reported_value=reported_value,
            source_value=None,
            original_source="",
            source_reference="",
            reporting_date="",
            collection_date=now_iso,
            metric_definition="",
            reporting_period="",
            status="MISSING_SOURCE",
            message=f"No authoritative source record provided for '{metric_name}'.",
        )

    src_val = source_record.get("value")
    if src_val is not None and reported_value != src_val:
        return SourceVerificationResult(
            metric_name=metric_name,
            reported_value=reported_value,
            source_value=src_val,
            original_source=str(source_record.get("original_source", "")),
            source_reference=str(source_record.get("source_reference", "")),
            reporting_date=str(source_record.get("reporting_date", "")),
            collection_date=str(source_record.get("collection_date", now_iso)),
            metric_definition=str(source_record.get("metric_definition", "")),
            reporting_period=str(source_record.get("reporting_period", "")),
            status="SOURCE_CONFLICT",
            message=(
                f"Reported value ({reported_value}) does not match source record ({src_val})."
            ),
        )

    return SourceVerificationResult(
        metric_name=metric_name,
        reported_value=reported_value,
        source_value=src_val,
        original_source=str(source_record.get("original_source", "")),
        source_reference=str(source_record.get("source_reference", "")),
        reporting_date=str(source_record.get("reporting_date", "")),
        collection_date=str(source_record.get("collection_date", now_iso)),
        metric_definition=str(source_record.get("metric_definition", "")),
        reporting_period=str(source_record.get("reporting_period", "")),
        status="VERIFIED",
        message="Reported value matches authoritative source metadata.",
    )


def summarize_source_coverage(results: List[SourceVerificationResult]) -> Dict[str, object]:
    total = len(results)
    verified = sum(1 for r in results if r.status == "VERIFIED")
    conflicts = sum(1 for r in results if r.status == "SOURCE_CONFLICT")
    missing = sum(1 for r in results if r.status == "MISSING_SOURCE")
    ai_unverified = sum(1 for r in results if r.status == "AI_UNVERIFIED")
    coverage_pct = round((verified / total) * 100.0, 1) if total > 0 else 0.0
    return {
        "total_metrics": total,
        "verified": verified,
        "conflicts": conflicts,
        "missing_sources": missing,
        "ai_unverified": ai_unverified,
        "source_coverage_pct": coverage_pct,
        "results": [asdict(r) for r in results],
    }
