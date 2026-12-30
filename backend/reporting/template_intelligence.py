"""Reusable presentation template intelligence & dynamic slide-role resolver (v5.5.0).

Trained on 8 accessible Cogwheel reference decks (2 of 10 returned permission denied).
Resolves canonical slide roles dynamically from slide headers/kickers so scoped
Google Slides updates work on ANY template — both ``p1..p16`` and custom ``h...`` IDs.
"""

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
    "standard_17_split_keywords": {
        "template_id": "standard_17_split_keywords",
        "name": "17-Slide Final Deck (Split Tracked Keywords)",
        "slide_count": 17,
        "notes": "Observed in The Alexandrian, Hotel Fauchère, and The Nines when >10 tracked keywords span 2 slides.",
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

# Maps default template IDs (from old_baseline_sheraton) -> canonical role
DEFAULT_ID_TO_ROLE: Dict[str, str] = {
    "p1": "cover",
    "ob_rules": "ob_rules",
    "p2": "glance",
    "p3": "desktop_trend",
    "p4": "mobile_trend",
    "p5": "keyword_portfolio",
    "p6": "tracked_keywords",
    "p7": "extra_keywords",
    "p8": "link_authority",
    "p9": "comp_set",
    "p10": "ai_visibility",
    "p11": "ai_topics",
    "p12": "ai_sov",
    "p13": "work_completed",
    "p14": "whats_next",
    "p15": "appendix_a1",
    "p16": "appendix_a2",
}


def detect_slide_role(text: str, index: int = 0) -> str:
    """Detect canonical Cogwheel slide role from plain extracted text."""
    up = (text or "").upper()
    head = "\n".join(ln.strip() for ln in up.splitlines()[:6] if ln.strip())
    if "OLD BASELINE VERSION" in up and "DELETE THIS SLIDE" in up:
        return "ob_rules"
    if "FINAL AT A GLANCE" in head:
        return "glance"
    if "ORGANIC TREND" in head and "DESKTOP" in head:
        return "desktop_trend"
    if "ORGANIC TREND" in head and "MOBILE" in head:
        return "mobile_trend"
    if "KEYWORD PORTFOLIO" in head:
        return "keyword_portfolio"
    if "YOUR TRACKED KEYWORDS" in head or ("TRACKED KEYWORD" in head and "SEARCHES /MO" in head):
        return "tracked_keywords"
    if "KEYWORDS WE ALSO HELPED RANK" in head:
        return "extra_keywords"
    if "LINK AUTHORITY" in head:
        return "link_authority"
    if "COMP SET BENCHMARK" in head or ("EST. TRAFFIC / MO" in head and "AI VISIBILITY" in head):
        return "comp_set"
    if "AI VISIBILITY BY TOPIC" in head:
        return "ai_topics"
    if "AI SHARE OF VOICE" in head:
        return "ai_sov"
    if "AI VISIBILITY" in head:
        return "ai_visibility"
    if "WORK COMPLETED" in head:
        return "work_completed"
    if "WHAT’S NEXT" in head or "WHAT'S NEXT" in head:
        return "whats_next"
    if "APPENDIX A1" in head:
        return "appendix_a1"
    if "APPENDIX A2" in head:
        return "appendix_a2"
    if index == 0:
        return "cover"
    return "unknown"


def resolve_slide_roles_from_texts(slide_texts: Dict[str, str]) -> Dict[str, List[str]]:
    """Map canonical role -> list of actual presentation slide objectIds."""
    roles: Dict[str, List[str]] = {}
    for idx, (slide_id, text) in enumerate(slide_texts.items()):
        role = detect_slide_role(text, index=idx)
        roles.setdefault(role, []).append(slide_id)
    return roles


def extract_slide_texts_from_presentation_json(pres: Dict[str, Any]) -> Dict[str, str]:
    """Extract {slide_object_id: concatenated_text} from a Slides API Presentation JSON."""
    out: Dict[str, str] = {}
    for slide in pres.get("slides") or []:
        sid = slide.get("objectId")
        if not sid:
            continue
        chunks: List[str] = []
        for el in slide.get("pageElements") or []:
            shape = el.get("shape") or {}
            text_obj = shape.get("text") or {}
            parts = [
                te.get("textRun", {}).get("content", "")
                for te in text_obj.get("textElements") or []
            ]
            if parts:
                chunks.append("".join(parts).strip())
            table = el.get("table") or {}
            for row in table.get("tableRows") or []:
                row_vals = []
                for cell in row.get("tableCells") or []:
                    ctext = "".join(
                        te.get("textRun", {}).get("content", "")
                        for te in (cell.get("text") or {}).get("textElements") or []
                    ).strip()
                    row_vals.append(ctext)
                if any(row_vals):
                    chunks.append("\t".join(row_vals))
        out[sid] = "\n".join(chunks)
    return out


def remap_scoped_ops_to_deck(
    scoped_ops: List[Dict[str, Any]],
    slide_texts: Dict[str, str],
) -> List[Dict[str, Any]]:
    """Remap default ``p2..p16`` page scopes to the target deck's actual slide IDs.

    Works on standard ``p1..p16`` decks, 17-slide split-keyword decks, and decks
    with custom random IDs (e.g. ``h2758764...``, ``h70bf227...``, ``h5c70d80...``).
    """
    role_to_ids = resolve_slide_roles_from_texts(slide_texts)
    remapped: List[Dict[str, Any]] = []
    for item in scoped_ops:
        pages = item.get("pages")
        if not pages:
            remapped.append(dict(item))
            continue
        resolved: List[str] = []
        for p in pages:
            if p in slide_texts:
                resolved.append(p)
                continue
            role = DEFAULT_ID_TO_ROLE.get(p)
            if role and role in role_to_ids:
                resolved.extend(role_to_ids[role])
        # Deduplicate preserving order
        seen = set()
        deduped = [x for x in resolved if not (x in seen or seen.add(x))]
        if deduped:
            new_item = dict(item)
            new_item["pages"] = deduped
            remapped.append(new_item)
        else:
            # Skip safely rather than matching an unintended slide
            continue
    return remapped


def list_templates() -> List[Dict[str, Any]]:
    return list(TEMPLATE_PROFILES.values())


def get_template(template_id: str) -> Dict[str, Any] | None:
    return TEMPLATE_PROFILES.get((template_id or "").strip())
