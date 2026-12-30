"""Keyword Intelligence helpers (lower position = improvement, missing != 0)."""

from __future__ import annotations

from typing import Dict, List


def classify_keyword_movement(rows: List[Dict[str, object]]) -> Dict[str, object]:
    """Classify tracked keywords into improved, declined, unchanged, new, lost, missing."""
    improved = declined = unchanged = new_kw = lost_kw = missing = 0

    for row in rows:
        b = row.get("baseline_position")
        f = row.get("final_position")
        if b is None and f is None:
            missing += 1
        elif b is None and f is not None:
            new_kw += 1
        elif b is not None and f is None:
            lost_kw += 1
        else:
            b_num = float(b)
            f_num = float(f)
            if f_num < b_num:
                improved += 1
            elif f_num > b_num:
                declined += 1
            else:
                unchanged += 1

    return {
        "total_records": len(rows),
        "improved": improved,
        "declined": declined,
        "unchanged": unchanged,
        "new": new_kw,
        "lost": lost_kw,
        "missing": missing,
    }
