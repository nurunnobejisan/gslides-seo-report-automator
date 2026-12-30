"""Google Slides REST API adapter for team-wide web generation (v5.2.0).

Uses GOOGLE_SERVICE_ACCOUNT_JSON strictly from environment variables.
Never hardcodes credentials and never fabricates success when unconfigured.
"""

from __future__ import annotations

import json
import os
import re
from typing import Any, Dict, List


def extract_presentation_id(url_or_id: str) -> str:
    match = re.search(r"/presentation/d/([a-zA-Z0-9_-]+)", url_or_id or "")
    return match.group(1) if match else (url_or_id or "").strip()


def build_batch_update_requests(
    replacements: Dict[str, str],
    *,
    delete_ob_rules: bool = True,
    scoped_ops: List[Dict[str, Any]] | None = None,
) -> List[Dict[str, Any]]:
    """Build official Google Slides presentations.batchUpdate request bodies.

    When ``scoped_ops`` is provided, each entry emits a collision-free
    ``replaceAllText`` scoped to ``pageObjectIds`` when ``pages`` is present.
    """
    reqs: List[Dict[str, Any]] = []
    if delete_ob_rules:
        reqs.append({"deleteObject": {"objectId": "ob_rules"}})

    if scoped_ops:
        for item in scoped_ops:
            find_text = str(item.get("find") or "")
            replace_text = str(item.get("replace") or "")
            if find_text and find_text != replace_text:
                body: Dict[str, Any] = {
                    "containsText": {"text": find_text, "matchCase": True},
                    "replaceText": replace_text,
                }
                pages = item.get("pages")
                if isinstance(pages, list) and pages:
                    body["pageObjectIds"] = [str(p) for p in pages]
                reqs.append({"replaceAllText": body})
        return reqs

    for find_text, replace_text in sorted(replacements.items(), key=lambda kv: len(kv[0]), reverse=True):
        if find_text and find_text != replace_text:
            reqs.append(
                {
                    "replaceAllText": {
                        "containsText": {"text": str(find_text), "matchCase": True},
                        "replaceText": str(replace_text),
                    }
                }
            )
    return reqs


def is_configured() -> bool:
    return bool(os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON", "").strip())


def get_oauth_client_id() -> str:
    return os.getenv("GOOGLE_OAUTH_CLIENT_ID", "").strip()


def _rgb(r: int, g: int, b: int) -> Dict[str, float]:
    return {"red": r / 255.0, "green": g / 255.0, "blue": b / 255.0}


BADGE_PALETTE: Dict[str, Dict[str, Dict[str, float]]] = {
    # Exact Cogwheel semantic pill palette
    "better":  {"bg": _rgb(230, 240, 220), "fg": _rgb(46, 97, 0)},    # #E6F0DC / #2E6100
    "worse":   {"bg": _rgb(249, 227, 216), "fg": _rgb(166, 58, 0)},   # #F9E3D8 / #A63A00
    "neutral": {"bg": _rgb(236, 235, 242), "fg": _rgb(74, 70, 86)},   # #ECEBF2 / #4A4656
}


def build_badge_color_requests(pres_json: Dict[str, Any] | None) -> List[Dict[str, Any]]:
    """Build Slides API requests that recolor every ▲ / ▼ / ● pill to match its data."""
    if not isinstance(pres_json, dict):
        return []
    reqs: List[Dict[str, Any]] = []
    for slide in pres_json.get("slides") or []:
        for el in slide.get("pageElements") or []:
            sh = el.get("shape")
            if not isinstance(sh, dict) or "text" not in sh:
                continue
            txt = "".join(
                (r.get("textRun") or {}).get("content", "")
                for r in (sh["text"].get("textElements") or [])
            ).strip()
            if not txt or len(txt) > 36 or "\n" in txt:
                continue
            bg = (
                sh.get("shapeProperties", {})
                .get("shapeBackgroundFill", {})
                .get("solidFill", {})
                .get("color", {})
                .get("rgbColor")
            )
            if not bg:
                continue
            if "▲" in txt:
                kind = "better"
            elif "▼" in txt:
                kind = "worse"
            elif "●" in txt:
                kind = "neutral"
            else:
                continue
            col = BADGE_PALETTE[kind]
            oid = el["objectId"]
            sz = el.get("size") or {}
            tr = el.get("transform") or {}
            width_pt = (sz.get("width", {}).get("magnitude", 0) * tr.get("scaleX", 1)) / 12700.0
            reqs.append({
                "updateShapeProperties": {
                    "objectId": oid,
                    "shapeProperties": {
                        "shapeBackgroundFill": {"solidFill": {"color": {"rgbColor": col["bg"]}}}
                    },
                    "fields": "shapeBackgroundFill.solidFill.color",
                }
            })
            style: Dict[str, Any] = {
                "foregroundColor": {"opaqueColor": {"rgbColor": col["fg"]}}
            }
            fields = "foregroundColor"
            # Prevent narrow template pills from wrapping text onto 2 lines
            if width_pt and width_pt < 105 and len(txt) >= 10:
                style["fontSize"] = {"magnitude": 10, "unit": "PT"}
                fields = "foregroundColor,fontSize"
            reqs.append({
                "updateTextStyle": {
                    "objectId": oid,
                    "textRange": {"type": "ALL"},
                    "style": style,
                    "fields": fields,
                }
            })
    return reqs


def build_layout_autofit_requests(pres_json: Dict[str, Any] | None) -> List[Dict[str, Any]]:
    """Auto-fit narrow single-line textboxes and long pill labels to stop wrapping."""
    if not isinstance(pres_json, dict):
        return []
    reqs: List[Dict[str, Any]] = []
    for slide in pres_json.get("slides") or []:
        for el in slide.get("pageElements") or []:
            sh = el.get("shape")
            if not isinstance(sh, dict) or "text" not in sh:
                continue
            oid = el.get("objectId")
            if not oid:
                continue
            raw = "".join(
                (r.get("textRun") or {}).get("content", "")
                for r in (sh["text"].get("textElements") or [])
            )
            lines = [ln.strip() for ln in raw.replace("\x0b", "\n").splitlines() if ln.strip()]
            if len(lines) != 1:
                continue
            txt = lines[0]
            sz = el.get("size") or {}
            tr = el.get("transform") or {}
            w = (sz.get("width", {}).get("magnitude", 0) * tr.get("scaleX", 1)) / 12700.0
            h = (sz.get("height", {}).get("magnitude", 0) * tr.get("scaleY", 1)) / 12700.0
            fs = next(
                (
                    (r.get("textRun") or {}).get("style", {}).get("fontSize", {}).get("magnitude")
                    for r in (sh["text"].get("textElements") or [])
                    if (r.get("textRun") or {}).get("content", "").strip()
                ),
                None,
            )
            if not fs or w <= 0:
                continue
            # Shorten long NOT AVAILABLE inside narrow pills
            if "● NOT AVAILABLE" in txt and w < 125:
                reqs.append({"deleteText": {"objectId": oid, "textRange": {"type": "ALL"}}})
                reqs.append({"insertText": {"objectId": oid, "insertionIndex": 0, "text": "● N/A"}})
                reqs.append({
                    "updateTextStyle": {
                        "objectId": oid,
                        "textRange": {"type": "ALL"},
                        "style": {"fontSize": {"magnitude": 11, "unit": "PT"}},
                        "fields": "fontSize",
                    }
                })
                continue
            # Step down font size proportionally if single-line text overflows box width
            est_w = len(txt) * float(fs) * 0.56
            if est_w > w * 1.12 and h < float(fs) * 2.1:
                scaled_pt = max(9.5, round(float(fs) * (w / est_w) * 0.98, 1))
                if scaled_pt < float(fs) - 0.4:
                    reqs.append({
                        "updateTextStyle": {
                            "objectId": oid,
                            "textRange": {"type": "ALL"},
                            "style": {"fontSize": {"magnitude": scaled_pt, "unit": "PT"}},
                            "fields": "fontSize",
                        }
                    })
    return reqs


def _remap_ops_if_possible(
    scoped_ops: List[Dict[str, Any]] | None,
    pres_json: Dict[str, Any] | None,
) -> List[Dict[str, Any]] | None:
    if not scoped_ops or not pres_json:
        return scoped_ops
    from backend.reporting.template_intelligence import (
        extract_slide_texts_from_presentation_json,
        remap_scoped_ops_to_deck,
    )

    slide_texts = extract_slide_texts_from_presentation_json(pres_json)
    return remap_scoped_ops_to_deck(scoped_ops, slide_texts) if slide_texts else scoped_ops


def apply_replacements_with_oauth_token(
    target_url: str,
    replacements: Dict[str, str],
    access_token: str,
    *,
    delete_ob_rules: bool = True,
    scoped_ops: List[Dict[str, Any]] | None = None,
    deck_title: str = "",
) -> Dict[str, Any]:
    """Apply replacements via Google Slides REST API v1 using a user OAuth Bearer token."""
    import urllib.error
    import urllib.request

    token = (access_token or "").strip()
    if not token:
        raise ValueError("Missing Google OAuth access token.")

    presentation_id = extract_presentation_id(target_url)
    if not presentation_id:
        raise ValueError("Invalid target_url: missing Google Slides presentation ID.")

    base_url = f"https://slides.googleapis.com/v1/presentations/{presentation_id}"
    endpoint = f"{base_url}:batchUpdate"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }

    # Resolve real slide IDs dynamically (works on both p1..p16 and custom h... templates)
    pres_json: Dict[str, Any] | None = None
    if scoped_ops:
        try:
            fields = "slides(objectId,pageElements(shape(text(textElements(textRun(content)))),table(tableRows(tableCells(text(textElements(textRun(content))))))))"
            get_req = urllib.request.Request(f"{base_url}?fields={fields}", headers={"Authorization": f"Bearer {token}"})
            with urllib.request.urlopen(get_req, timeout=20) as resp:
                pres_json = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            if exc.code == 401:
                raise PermissionError("Google OAuth token expired or invalid. Please sign in again.") from exc
            if exc.code == 403:
                detail = exc.read().decode("utf-8", errors="ignore")[:300]
                raise PermissionError(f"Permission denied on this Google Slides deck: {detail}") from exc
        except Exception:
            pres_json = None

    effective_ops = _remap_ops_if_possible(scoped_ops, pres_json)

    def _post(reqs: List[Dict[str, Any]]) -> None:
        data = json.dumps({"requests": reqs}).encode("utf-8")
        req = urllib.request.Request(endpoint, data=data, headers=headers, method="POST")
        with urllib.request.urlopen(req, timeout=30) as resp:
            resp.read()

    if delete_ob_rules:
        try:
            _post([{"deleteObject": {"objectId": "ob_rules"}}])
        except urllib.error.HTTPError as exc:
            if exc.code == 401:
                raise PermissionError("Google OAuth token expired or invalid. Please sign in again.") from exc
        except Exception:
            pass

    text_reqs = build_batch_update_requests(replacements, delete_ob_rules=False, scoped_ops=effective_ops)
    if text_reqs:
        try:
            _post(text_reqs)
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="ignore")[:300]
            if exc.code == 401:
                raise PermissionError("Google OAuth token expired or invalid. Please sign in again.") from exc
            if exc.code == 403:
                raise PermissionError(f"Permission denied on this Google Slides deck: {detail}") from exc
            raise RuntimeError(f"Google Slides API HTTP {exc.code}: {detail}") from exc

    badge_reqs_applied = 0
    autofit_reqs_applied = 0
    try:
        get_req = urllib.request.Request(base_url, headers=headers, method="GET")
        with urllib.request.urlopen(get_req, timeout=20) as resp:
            updated_pres = json.loads(resp.read().decode("utf-8"))
        badge_reqs = build_badge_color_requests(updated_pres)
        autofit_reqs = build_layout_autofit_requests(updated_pres)
        post_reqs = badge_reqs + autofit_reqs
        if post_reqs:
            _post(post_reqs)
            badge_reqs_applied = len(badge_reqs)
            autofit_reqs_applied = len(autofit_reqs)
    except Exception:
        pass

    renamed = False
    clean_title = (deck_title or "").strip()
    if clean_title:
        try:
            drive_url = f"https://www.googleapis.com/drive/v3/files/{presentation_id}"
            drive_req = urllib.request.Request(
                drive_url,
                data=json.dumps({"name": clean_title}).encode("utf-8"),
                headers=headers,
                method="PATCH",
            )
            with urllib.request.urlopen(drive_req, timeout=15) as resp:
                resp.read()
            renamed = True
        except Exception:
            renamed = False

    return {
        "ok": True,
        "auth_mode": "oauth",
        "presentation_id": presentation_id,
        "url": f"https://docs.google.com/presentation/d/{presentation_id}/edit",
        "suggested_deck_title": clean_title or None,
        "deck_renamed": renamed,
        "requests_applied": len(text_reqs) + badge_reqs_applied + autofit_reqs_applied,
        "badges_recolored": badge_reqs_applied // 2,
        "autofit_adjustments": autofit_reqs_applied,
    }


def apply_replacements_live(
    target_url: str,
    replacements: Dict[str, str],
    *,
    delete_ob_rules: bool = True,
    scoped_ops: List[Dict[str, Any]] | None = None,
) -> Dict[str, Any]:
    """Apply replacements to a copied Google Slides deck via Service Account."""
    raw_creds = os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON", "").strip()
    if not raw_creds:
        raise RuntimeError(
            "GOOGLE_SERVICE_ACCOUNT_JSON is not configured. "
            "Set it in your backend host environment variables to enable 1-click Google Slides editing."
        )

    presentation_id = extract_presentation_id(target_url)
    if not presentation_id:
        raise ValueError("Invalid target_url: missing Google Slides presentation ID.")

    from google.oauth2 import service_account
    from googleapiclient.discovery import build

    info = json.loads(raw_creds)
    creds = service_account.Credentials.from_service_account_info(
        info, scopes=["https://www.googleapis.com/auth/presentations"]
    )
    service = build("slides", "v1", credentials=creds, cache_discovery=False)

    # Resolve real slide IDs dynamically (works on both p1..p16 and custom h... templates)
    pres_json: Dict[str, Any] | None = None
    if scoped_ops:
        try:
            pres_json = service.presentations().get(
                presentationId=presentation_id,
                fields="slides(objectId,pageElements(shape(text(textElements(textRun(content)))),table(tableRows(tableCells(text(textElements(textRun(content))))))))",
            ).execute()
        except Exception:
            pres_json = None
    effective_ops = _remap_ops_if_possible(scoped_ops, pres_json)

    # Optionally delete ob_rules first (ignore if already removed)
    if delete_ob_rules:
        try:
            service.presentations().batchUpdate(
                presentationId=presentation_id,
                body={"requests": [{"deleteObject": {"objectId": "ob_rules"}}]},
            ).execute()
        except Exception:
            pass

    text_reqs = build_batch_update_requests(replacements, delete_ob_rules=False, scoped_ops=effective_ops)
    if text_reqs:
        service.presentations().batchUpdate(
            presentationId=presentation_id,
            body={"requests": text_reqs},
        ).execute()

    return {
        "ok": True,
        "presentation_id": presentation_id,
        "url": f"https://docs.google.com/presentation/d/{presentation_id}/edit",
        "requests_applied": len(text_reqs),
    }
