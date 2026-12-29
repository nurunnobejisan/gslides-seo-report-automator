from backend.api.server import REPORT_HISTORY, handle_api_request


def test_api_health_dictionary_and_blueprint():
    s, body = handle_api_request("GET", "/api/health")
    assert s == 200 and body["version"] == "2.4.0"

    s, body = handle_api_request("GET", "/api/metrics/dictionary")
    assert s == 200 and len(body["metrics"]) >= 10

    s, body = handle_api_request("GET", "/api/blueprint")
    assert s == 200 and len(body["slides"]) >= 12


def test_api_validate_and_report_workflow():
    REPORT_HISTORY.clear()
    bad_payload = {
        "meta": {
            "hotel_name": "Invalid Hotel",
            "program_period": "2026-01-01 to 2026-12-31",
            "baseline_date": "2026-01-01",
            "final_date": "2026-12-31",
            "ai_baseline_week": "2026-09-07",
            "ai_final_week": "2026-09-07",
        }
    }
    s, body = handle_api_request("POST", "/api/report", bad_payload)
    assert s == 422

    good_payload = {
        "meta": {
            "hotel_name": "Valid Hotel",
            "program_period": "2026-01-01 to 2026-12-31",
            "baseline_date": "2026-01-01",
            "final_date": "2026-12-31",
            "ai_baseline_week": "2026-01-05",
            "ai_final_week": "2026-12-21",
        },
        "kpi_glance": {"organic_traffic_baseline": 7400, "organic_traffic_final": 8300},
        "work_completed": {"pages": 10},
    }
    s, body = handle_api_request("POST", "/api/report", good_payload)
    assert s == 200
    assert body["report"]["metrics"]["work_completed_total"] == 10

    s, hist = handle_api_request("GET", "/api/history")
    assert s == 200 and len(hist["reports"]) == 1
