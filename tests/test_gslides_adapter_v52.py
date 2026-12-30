import base64

from backend.api.server import handle_api_request
from backend.integrations.google_slides_adapter import build_batch_update_requests, extract_presentation_id


def test_gslides_adapter_helpers():
    assert extract_presentation_id(
        "https://docs.google.com/presentation/d/1y1SIfsHjcskVoCJmlyNbYh9Es2MwEkgsc17dUaPE578/edit"
    ) == "1y1SIfsHjcskVoCJmlyNbYh9Es2MwEkgsc17dUaPE578"
    reqs = build_batch_update_requests({"old": "new", "same": "same"}, delete_ob_rules=True)
    assert len(reqs) == 2
    assert "deleteObject" in reqs[0]
    assert "replaceAllText" in reqs[1]


def test_api_generate_slides_dry_run_with_csv(monkeypatch):
    monkeypatch.delenv("GOOGLE_SERVICE_ACCOUNT_JSON", raising=False)
    csv_bytes = b"Address,Content Type,Indexability\nhttps://example.com/,text/html,Indexable\n"
    payload = {
        "client": "Team Hotel",
        "domain": "teamhotel.com",
        "brand": "TEAM BRAND",
        "target_url": "https://docs.google.com/presentation/d/1abcDEFghiJKLmnoPQRstuVWX/edit",
        "dry_run": True,
        "files": [
            {
                "name": "internal_all.csv",
                "content_b64": base64.b64encode(csv_bytes).decode("ascii"),
            }
        ],
    }
    s, body = handle_api_request("POST", "/api/generate-slides", payload)
    assert s == 200
    assert body["ok"] is True
    assert body["replacements"]["SHERATON FORT WORTH DOWNTOWN HOTEL"] == "Team Hotel"
    assert body["replacements"]["64"] == "1 (indexable HTML)"

    # Without dry_run and without credentials -> honest 503, never fake success
    payload["dry_run"] = False
    s2, body2 = handle_api_request("POST", "/api/generate-slides", payload)
    assert s2 == 503
    assert body2["gslides_configured"] is False


def test_api_extract_single_file_and_generate_from_extracted(monkeypatch):
    monkeypatch.delenv("GOOGLE_SERVICE_ACCOUNT_JSON", raising=False)
    csv_bytes = b"Address,Content Type,Indexability\nhttps://example.com/,text/html,Indexable\nhttps://example.com/about,text/html,Indexable\n"
    s, ex = handle_api_request(
        "POST",
        "/api/extract-file",
        {"name": "internal_all.csv", "content_b64": base64.b64encode(csv_bytes).decode("ascii")},
    )
    assert s == 200
    assert ex["ok"] is True
    assert ex["slot"] == "sf"
    assert ex["data"]["indexable_html"] == 2

    s2, gen = handle_api_request(
        "POST",
        "/api/generate-slides",
        {
            "client": "Chunked Hotel",
            "domain": "chunkedhotel.com",
            "target_url": "https://docs.google.com/presentation/d/1abcDEFghiJKLmnoPQRstuVWX/edit",
            "dry_run": True,
            "extracted": {ex["slot"]: ex["data"]},
        },
    )
    assert s2 == 200
    assert gen["replacements"]["64"] == "2 (indexable HTML)"
