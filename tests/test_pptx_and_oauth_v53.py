import base64
import io

from pptx import Presentation

from backend.api import server
from backend.api.server import handle_api_request


def test_api_export_pptx_valid_deck_without_credentials():
    payload = {
        "client": "Hotel Test PPTX",
        "domain": "hoteltest.com",
        "brand": "TEST COLLECTION",
        "extracted": {
            "trend": {
                "source": "overview-trend.xlsx",
                "baseline_month": "2025-12",
                "final_month": "2026-12",
                "traffic_baseline": 7806,
                "traffic_final": 4299,
            },
            "pos": {
                "source": "organic.Positions-us.xlsx",
                "final_buckets": {"1_3": 89, "4_10": 184, "11_20": 225, "21_100": 851},
                "prev_buckets": {"1_3": 87, "4_10": 182, "11_20": 220, "21_100": 827},
                "top_10_keywords": [
                    {"keyword": "hotel la jolla shores", "volume": 14800, "prev": 4, "final": 3}
                ],
            },
            "sf": {
                "source": "internal_all.csv",
                "total_urls": 123,
                "html_urls": 26,
                "indexable_html": 23,
            },
        },
    }
    status, body = handle_api_request("POST", "/api/export-pptx", payload)
    assert status == 200
    assert body["ok"] is True
    assert body["filename"] == "hotel_test_pptx_seo_report.pptx"
    assert body["slides_count"] == 15

    raw = base64.b64decode(body["content_b64"])
    assert raw[:2] == b"PK"
    prs = Presentation(io.BytesIO(raw))
    assert len(prs.slides) == 15
    all_text = "\n".join(
        [shape.text for slide in prs.slides for shape in slide.shapes if shape.has_text_frame]
        + [cell.text for slide in prs.slides for shape in slide.shapes if shape.has_table for row in shape.table.rows for cell in row.cells]
    )
    assert "Hotel Test PPTX" in all_text
    assert "4,299" in all_text
    assert "89" in all_text
    assert "851" in all_text
    assert "89 + 184 + 225 + 851 = 1,349" in all_text
    assert "Appendix A1" in all_text or "APPENDIX A1" in all_text
    assert "Appendix A2" in all_text or "APPENDIX A2" in all_text
    assert "Pos #?" not in all_text
    assert "NOT AVAILABLE" in all_text


def test_api_health_oauth_and_generate_with_oauth_token(monkeypatch):
    monkeypatch.setenv("GOOGLE_OAUTH_CLIENT_ID", "123456.apps.googleusercontent.com")
    s, health = handle_api_request("GET", "/api/health")
    assert s == 200
    assert health["oauth_configured"] is True
    assert health["google_oauth_client_id"] == "123456.apps.googleusercontent.com"

    captured = {}

    def fake_oauth_apply(target_url, replacements, access_token, **kwargs):
        captured["target_url"] = target_url
        captured["token"] = access_token
        captured["count"] = len(replacements)
        return {
            "ok": True,
            "auth_mode": "oauth",
            "url": target_url,
            "requests_applied": len(replacements),
        }

    monkeypatch.setattr(server, "apply_replacements_with_oauth_token", fake_oauth_apply)
    monkeypatch.delenv("GOOGLE_SERVICE_ACCOUNT_JSON", raising=False)

    s2, res = handle_api_request(
        "POST",
        "/api/generate-slides",
        {
            "client": "OAuth Hotel",
            "domain": "oauthhotel.com",
            "target_url": "https://docs.google.com/presentation/d/1abcDEFghiJKLmnoPQRstuVWX/edit",
            "google_access_token": "ya29.test-token",
            "extracted": {},
        },
    )
    assert s2 == 200
    assert res["ok"] is True
    assert res["auth_mode"] == "oauth"
    assert captured["token"] == "ya29.test-token"
    assert captured["count"] > 0
