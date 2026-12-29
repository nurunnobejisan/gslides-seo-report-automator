"""Post-generation Google Slides validator using gslides CLI (or injected text for tests)."""

from __future__ import annotations

import re
import subprocess
from typing import Dict, List, Optional

from cross_slide_validator import check_slide_texts


def parse_slides_read_output(raw_text: str) -> Dict[str, str]:
    """Parse output of `gslides readonly read <ID>` into {slide_id: text}."""
    slides: Dict[str, str] = {}
    current_id: Optional[str] = None
    buffer: List[str] = []

    for line in raw_text.splitlines():
        m = re.match(r"^---\s*Slide\s+\d+\s*\(([^)]+)\)\s*---$", line.strip())
        if m:
            if current_id is not None:
                slides[current_id] = "\n".join(buffer).strip()
            current_id = m.group(1).strip()
            buffer = []
        elif current_id is not None:
            buffer.append(line)

    if current_id is not None:
        slides[current_id] = "\n".join(buffer).strip()

    return slides


def verify_presentation(
    presentation_id: str,
    *,
    raw_slides_text: Optional[str] = None,
) -> Dict[str, object]:
    """Verify a generated presentation for placeholders, formatting, and contradictions.

    Never modifies the presentation. Read-only validation only.
    """
    if raw_slides_text is None:
        result = subprocess.run(
            ["gslides", "readonly", "read", presentation_id],
            capture_output=True,
            text=True,
            timeout=60,
        )
        if result.returncode != 0:
            raise RuntimeError(
                f"Failed to read presentation {presentation_id}: {result.stderr or result.stdout}"
            )
        raw_slides_text = result.stdout

    slide_texts = parse_slides_read_output(raw_slides_text)
    issues = check_slide_texts(slide_texts)
    critical_count = sum(1 for i in issues if i["severity"] == "CRITICAL")

    return {
        "presentation_id": presentation_id,
        "slides_inspected": len(slide_texts),
        "critical_issues": critical_count,
        "total_issues": len(issues),
        "passed": critical_count == 0,
        "issues": issues,
    }
