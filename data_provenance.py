"""Data provenance ledger for full metric traceability."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Dict, List, Optional

ALLOWED_DATA_CLASSES = {
    "VERIFIED DATA",
    "CALCULATED DATA",
    "UNVERIFIED DATA",
    "AI-GENERATED INTERPRETATIONS",
    "MANUAL INPUT",
}


@dataclass
class ProvenanceRecord:
    metric_name: str
    original_value: object
    original_source: str
    source_reference: str
    collection_timestamp: str
    reporting_period: str
    extraction_method: str
    verification_status: str
    data_class: str
    calculation_method: Optional[str] = None
    transformation_history: List[str] = field(default_factory=list)
    confidence: str = "UNSPECIFIED"

    def __post_init__(self) -> None:
        if self.data_class not in ALLOWED_DATA_CLASSES:
            raise ValueError(
                f"Invalid data_class '{self.data_class}'. "
                f"Must be one of: {sorted(ALLOWED_DATA_CLASSES)}"
            )


class ProvenanceLedger:
    """Stores provenance records for every factual or calculated report metric."""

    def __init__(self) -> None:
        self._records: Dict[str, ProvenanceRecord] = {}

    def record(
        self,
        metric_name: str,
        original_value: object,
        *,
        original_source: str,
        source_reference: str = "",
        reporting_period: str = "",
        extraction_method: str = "manual_json",
        verification_status: str = "NOT_VERIFIED",
        data_class: str = "MANUAL INPUT",
        calculation_method: Optional[str] = None,
        confidence: str = "MEDIUM",
    ) -> ProvenanceRecord:
        entry = ProvenanceRecord(
            metric_name=metric_name,
            original_value=original_value,
            original_source=original_source,
            source_reference=source_reference,
            collection_timestamp=datetime.now(timezone.utc).isoformat(),
            reporting_period=reporting_period,
            extraction_method=extraction_method,
            verification_status=verification_status,
            data_class=data_class,
            calculation_method=calculation_method,
            confidence=confidence,
        )
        self._records[metric_name] = entry
        return entry

    def get(self, metric_name: str) -> Optional[ProvenanceRecord]:
        return self._records.get(metric_name)

    def summary_counts(self) -> Dict[str, int]:
        counts: Dict[str, int] = {
            "total": len(self._records),
            "verified": 0,
            "calculated": 0,
            "unverified": 0,
        }
        for rec in self._records.values():
            if rec.verification_status == "PASS" or rec.data_class == "VERIFIED DATA":
                counts["verified"] += 1
            elif rec.data_class == "CALCULATED DATA":
                counts["calculated"] += 1
            else:
                counts["unverified"] += 1
        return counts

    def to_dict(self) -> List[Dict[str, object]]:
        return [asdict(rec) for rec in self._records.values()]
