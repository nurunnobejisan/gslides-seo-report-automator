"""Cross-slide consistency validator to catch contradictions before delivery."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from typing import Dict, List


@dataclass(frozen=True)
class ConsistencyIssue:
    issue_id: str
    slides: str
    severity: str  # "CRITICAL", "WARNING"
    message: str
    evidence: str


def check_slide_texts(slide_texts: Dict[str, str]) -> List[Dict[str, str]]:
    """Inspect extracted text per slide ID and flag cross-slide & intra-slide contradictions."""
    issues: List[ConsistencyIssue] = []

    for slide_id, text in slide_texts.items():
        # Detect "$00" disguised missing revenue
        if re.search(r"\$00\b", text):
            issues.append(
                ConsistencyIssue(
                    issue_id="MISSING_REVENUE_ZERO_DOLLAR",
                    slides=slide_id,
                    severity="CRITICAL",
                    message="Revenue appears as '$00' (missing data disguised as zero).",
                    evidence="Matched '$00' token.",
                )
            )

        # Detect trailing decimal typo like "79.%"
        trailing_dec = re.findall(r"\b\d+\.%", text)
        if trailing_dec:
            issues.append(
                ConsistencyIssue(
                    issue_id="MALFORMED_PERCENTAGE",
                    slides=slide_id,
                    severity="WARNING",
                    message=f"Malformed percentage formatting detected: {trailing_dec}",
                    evidence=", ".join(trailing_dec),
                )
            )

        # Detect negative zero like "-0 pts" or "−0 pts"
        if re.search(r"[-−]0(?:\.0+)?\s*pts\b", text, re.IGNORECASE):
            issues.append(
                ConsistencyIssue(
                    issue_id="NEGATIVE_ZERO_PTS",
                    slides=slide_id,
                    severity="WARNING",
                    message="Negative zero ('-0 pts') detected.",
                    evidence="Matched '-0 pts' pattern.",
                )
            )

        # Detect mixed up-arrow + negative percent badge e.g. "▲ +0.9k(-12.2%)"
        mixed_chip = re.findall(r"▲\s*\+[^\n]*\(-\d+(?:\.\d+)?%\)", text)
        if mixed_chip:
            issues.append(
                ConsistencyIssue(
                    issue_id="CONTRADICTORY_DIRECTION_BADGE",
                    slides=slide_id,
                    severity="CRITICAL",
                    message="Badge mixes upward arrow/positive delta with negative percentage.",
                    evidence="; ".join(mixed_chip),
                )
            )

        # Detect unreplaced template markers
        for marker in ("EXAMPLE · DUMMY DATA", "DUMMY DATA", "[insert of VERY short analysis"):
            if marker.lower() in text.lower():
                issues.append(
                    ConsistencyIssue(
                        issue_id="UNREPLACED_PLACEHOLDER",
                        slides=slide_id,
                        severity="CRITICAL",
                        message=f"Unreplaced template marker found: '{marker}'",
                        evidence=marker,
                    )
                )

    # Cross-check Slide 14 headline optimization count vs "All work, total"
    p13 = slide_texts.get("p13", "")
    if p13:
        m_head = re.search(r"(\d+)\s+optimizations delivered", p13, re.IGNORECASE)
        m_total = re.search(r"All work,\s*total\s+(\d+)", p13, re.IGNORECASE)
        if m_head and m_total and m_head.group(1) != m_total.group(1):
            issues.append(
                ConsistencyIssue(
                    issue_id="WORK_TOTAL_HEADLINE_MISMATCH",
                    slides="p13",
                    severity="CRITICAL",
                    message=(
                        f"Work completed headline ({m_head.group(1)}) does not match "
                        f"table total ({m_total.group(1)})."
                    ),
                    evidence=f"headline={m_head.group(1)} vs table={m_total.group(1)}",
                )
            )

    return [asdict(i) for i in issues]
