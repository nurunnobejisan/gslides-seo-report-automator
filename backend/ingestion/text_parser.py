"""Plain-text parser extracting explicit key-value metric lines without guessing."""

from __future__ import annotations

import re
from typing import Any, Dict, List

_KV_PATTERN = re.compile(r"^\s*([A-Za-z][A-Za-z0-9 _\-/.]{1,50})\s*[:=]\s*(.+?)\s*$")


def parse_text_bytes(raw_bytes: bytes, filename: str) -> Dict[str, Any]:
    text = raw_bytes.decode("utf-8", errors="replace")
    pairs: List[Dict[str, str]] = []
    for line in text.splitlines():
        m = _KV_PATTERN.match(line)
        if m:
            pairs.append({"key": m.group(1).strip(), "value": m.group(2).strip()})
    return {
        "filename": filename,
        "format": "txt",
        "extracted_pairs": pairs,
        "line_count": len(text.splitlines()),
    }
