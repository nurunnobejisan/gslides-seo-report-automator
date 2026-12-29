"""JSON parser preserving unknown fields for user review."""

from __future__ import annotations

import json
from typing import Any, Dict

KNOWN_TOP_KEYS = {
    "template_url",
    "report_title",
    "delete_rules_slide",
    "meta",
    "kpi_glance",
    "organic_trend",
    "ai_share_of_voice",
    "work_completed",
    "appendix_a2",
    "exact_replacements",
}


def parse_json_bytes(raw_bytes: bytes, filename: str) -> Dict[str, Any]:
    data = json.loads(raw_bytes.decode("utf-8"))
    if not isinstance(data, dict):
        return {
            "filename": filename,
            "format": "json",
            "is_client_schema": False,
            "unknown_fields": [],
            "data": data,
        }
    unknown = sorted(k for k in data.keys() if k not in KNOWN_TOP_KEYS)
    is_client = bool(set(data.keys()) & {"meta", "kpi_glance", "work_completed"})
    return {
        "filename": filename,
        "format": "json",
        "is_client_schema": is_client,
        "unknown_fields": unknown,
        "data": data,
    }
