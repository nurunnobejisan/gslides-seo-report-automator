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
) -> List[Dict[str, Any]]:
    """Build official Google Slides presentations.batchUpdate request bodies."""
    reqs: List[Dict[str, Any]] = []
    if delete_ob_rules:
        reqs.append({"deleteObject": {"objectId": "ob_rules"}})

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


def apply_replacements_live(
    target_url: str,
    replacements: Dict[str, str],
    *,
    delete_ob_rules: bool = True,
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

    # Optionally delete ob_rules first (ignore if already removed)
    if delete_ob_rules:
        try:
            service.presentations().batchUpdate(
                presentationId=presentation_id,
                body={"requests": [{"deleteObject": {"objectId": "ob_rules"}}]},
            ).execute()
        except Exception:
            pass

    text_reqs = build_batch_update_requests(replacements, delete_ob_rules=False)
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
