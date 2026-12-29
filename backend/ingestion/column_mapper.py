"""Column-to-metric mapper backed by backend/processing/normalizer.py."""

from __future__ import annotations

from typing import Dict, List

from backend.processing.normalizer import canonicalize_metric_name


def map_columns(headers: List[str]) -> List[Dict[str, object]]:
    """Map source column names to canonical metrics with confidence scores."""
    mappings: List[Dict[str, object]] = []
    for col in headers:
        canonical = canonicalize_metric_name(col)
        if canonical is None:
            mappings.append(
                {
                    "source_column": col,
                    "canonical_metric": None,
                    "confidence": 0.0,
                    "needs_review": True,
                }
            )
        else:
            exact = col.strip().lower() == canonical
            mappings.append(
                {
                    "source_column": col,
                    "canonical_metric": canonical,
                    "confidence": 1.0 if exact else 0.9,
                    "needs_review": False,
                }
            )
    return mappings
