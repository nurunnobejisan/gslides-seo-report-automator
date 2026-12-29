"""Universal data normalization helpers with strict semantic mapping."""

from __future__ import annotations

from typing import Dict, Optional

# Only map exact aliases with compatible definitions.
CANONICAL_METRIC_ALIASES: Dict[str, str] = {
    "organic_traffic": "organic_traffic",
    "organic traffic": "organic_traffic",
    "est. organic traffic": "organic_traffic",
    "estimated organic traffic": "organic_traffic",
    "ranking_keywords": "ranking_keywords",
    "ranking keywords": "ranking_keywords",
    "referring_domains": "referring_domains",
    "referring domains": "referring_domains",
    "backlinks": "backlinks",
    "ai_visibility": "ai_visibility",
    "ai visibility": "ai_visibility",
}


def canonicalize_metric_name(raw_name: str) -> Optional[str]:
    """Return canonical metric key if definition-compatible, else None."""
    key = (raw_name or "").strip().lower()
    return CANONICAL_METRIC_ALIASES.get(key)
