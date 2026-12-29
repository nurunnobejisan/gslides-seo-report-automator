"""Data merging engine that prevents double-counting and flags conflicts."""

from __future__ import annotations

from typing import Any, Dict, List


def merge_metric_records(records: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Merge metric entries shaped as {'metric', 'period', 'value', 'source'}.

    - Identical (metric, period, value): flagged as DUPLICATE (not summed).
    - Differing values for same (metric, period): flagged as CONFLICT (never guessed).
    """
    merged: Dict[str, Dict[str, Any]] = {}
    duplicates: List[Dict[str, Any]] = []
    conflicts: List[Dict[str, Any]] = []

    for rec in records:
        metric = str(rec.get("metric", "")).strip()
        period = str(rec.get("period", "")).strip()
        value = rec.get("value")
        source = str(rec.get("source", ""))
        key = f"{metric}::{period}"

        if key not in merged:
            merged[key] = {
                "metric": metric,
                "period": period,
                "value": value,
                "sources": [source] if source else [],
                "status": "OK",
            }
            continue

        existing = merged[key]
        if existing["value"] == value:
            existing["sources"].append(source)
            duplicates.append(
                {
                    "metric": metric,
                    "period": period,
                    "value": value,
                    "sources": list(existing["sources"]),
                    "status": "DUPLICATE",
                }
            )
        else:
            existing["status"] = "CONFLICT"
            existing["sources"].append(source)
            conflicts.append(
                {
                    "metric": metric,
                    "period": period,
                    "existing_value": existing["value"],
                    "incoming_value": value,
                    "sources": list(existing["sources"]),
                    "status": "CONFLICT",
                }
            )

    return {
        "merged_count": len(merged),
        "merged": list(merged.values()),
        "duplicates": duplicates,
        "conflicts": conflicts,
        "has_conflicts": len(conflicts) > 0,
    }
