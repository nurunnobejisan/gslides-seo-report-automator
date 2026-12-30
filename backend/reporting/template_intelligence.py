"""Reusable presentation template intelligence profiles (v4.3.0)."""

from __future__ import annotations

from typing import Any, Dict, List

from backend.reporting.report_blueprint import export_blueprint

TEMPLATE_PROFILES: Dict[str, Dict[str, Any]] = {
    "standard_16_final": {
        "template_id": "standard_16_final",
        "name": "Standard 16-Slide Final SEO & AI Visibility Deck",
        "slide_count": 16,
        "notes": "Matches the observed 16-slide Cogwheel Final deck pattern (with optional ob_rules removal).",
        "slides": export_blueprint(),
    },
    "compact_10_11": {
        "template_id": "compact_10_11",
        "name": "Compact 10–11 Slide Executive Deck",
        "slide_count": 11,
        "notes": "Matches compact reference decks omitting secondary breakdown slides.",
        "slides": [s for s in export_blueprint() if s["required"]],
    },
}


def list_templates() -> List[Dict[str, Any]]:
    return list(TEMPLATE_PROFILES.values())


def get_template(template_id: str) -> Dict[str, Any] | None:
    return TEMPLATE_PROFILES.get((template_id or "").strip())
