"""Unified extraction engine dispatching CSV, XLSX, PDF, JSON, and TXT files."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

from backend.ingestion.column_mapper import map_columns
from backend.ingestion.csv_parser import parse_csv_bytes
from backend.ingestion.excel_parser import parse_excel_bytes
from backend.ingestion.file_classifier import classify_file
from backend.ingestion.json_parser import parse_json_bytes
from backend.ingestion.pdf_parser import parse_pdf_bytes
from backend.ingestion.text_parser import parse_text_bytes


def extract_file(raw_bytes: bytes, filename: str) -> Dict[str, Any]:
    """Classify, parse, and map columns for any supported upload."""
    ext = Path(filename or "").suffix.lower()
    category = classify_file(filename)

    if ext == ".csv":
        parsed = parse_csv_bytes(raw_bytes, filename)
        mappings = map_columns(parsed.get("headers", []))
        return {"category": category, "parsed": parsed, "column_mappings": mappings}

    if ext in (".xlsx", ".xls"):
        parsed = parse_excel_bytes(raw_bytes, filename)
        all_headers = []
        for s in parsed.get("sheets", []):
            all_headers.extend(s.get("headers", []))
        return {"category": category, "parsed": parsed, "column_mappings": map_columns(all_headers)}

    if ext == ".pdf":
        parsed = parse_pdf_bytes(raw_bytes, filename)
        return {"category": category, "parsed": parsed, "column_mappings": []}

    if ext == ".json":
        parsed = parse_json_bytes(raw_bytes, filename)
        return {"category": category, "parsed": parsed, "column_mappings": []}

    if ext == ".txt":
        parsed = parse_text_bytes(raw_bytes, filename)
        return {"category": category, "parsed": parsed, "column_mappings": []}

    return {
        "category": category,
        "parsed": {"filename": filename, "format": ext.lstrip("."), "status": "UNSUPPORTED"},
        "column_mappings": [],
    }
