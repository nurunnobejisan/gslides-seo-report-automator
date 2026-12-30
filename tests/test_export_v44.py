from backend.api.server import handle_api_request


def test_templates_and_export_endpoints():
    s, body = handle_api_request("GET", "/api/templates")
    assert s == 200 and len(body["templates"]) == 2

    sample = {
        "report_metadata": {"client_name": "Acme <Hotel>", "reporting_period": "2026"},
        "executive_summary": {"headline": "Traffic up +12.2%"},
        "metrics": {"organic_traffic": {"baseline": 7400, "final": 8300, "diff": 900, "pct_change": 12.16, "status": "OK"}},
    }
    s, bad = handle_api_request("POST", "/api/report/export", {"format": "csv"})
    assert s == 400

    s, csv_out = handle_api_request("POST", "/api/report/export", {"format": "csv", "report": sample})
    assert s == 200 and "organic_traffic" in csv_out["content"]

    s, html_out = handle_api_request("POST", "/api/report/export", {"format": "html", "report": sample})
    assert s == 200 and "&lt;Hotel&gt;" in html_out["content"]  # XSS escaped
