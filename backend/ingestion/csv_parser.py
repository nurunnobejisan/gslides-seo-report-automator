"""CSV parser with delimiter sniffing, encoding fallback, and provenance."""

from __future__ import annotations

import csv
import io
from typing import Any, Dict, List


def parse_csv_bytes(raw_bytes: bytes, filename: str) -> Dict[str, Any]:
    """Parse CSV bytes into structured rows while preserving original values."""
    text = None
    encoding_used = "utf-8-sig"
    for enc in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            text = raw_bytes.decode(enc)
            encoding_used = enc
            break
        except UnicodeDecodeError:
            continue

    if text is None or not text.strip():
        return {"filename": filename, "format": "csv", "headers": [], "rows": [], "encoding": encoding_used}

    sample = text[:2048]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
        delimiter = dialect.delimiter
    except csv.Error:
        delimiter = ","

    reader = csv.DictReader(io.StringIO(text), delimiter=delimiter)
    headers = list(reader.fieldnames or [])
    rows: List[Dict[str, str]] = [dict(r) for r in reader]

    return {
        "filename": filename,
        "format": "csv",
        "encoding": encoding_used,
        "delimiter": delimiter,
        "headers": headers,
        "row_count": len(rows),
        "rows": rows,
    }
