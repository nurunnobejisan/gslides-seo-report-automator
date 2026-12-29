from data_validator import validate_report_data


def test_validator_blocks_identical_ai_week():
    data = {
        "meta": {
            "hotel_name": "The Alexandrian",
            "program_period": "Jan 23, 2026 to Dec 27, 2026",
            "baseline_date": "January 23, 2026",
            "final_date": "December 27, 2026",
            "ai_baseline_week": "September 07, 2026",
            "ai_final_week": "September 07, 2026",
        },
        "kpi_glance": {
            "organic_revenue_baseline": 0,
            "organic_revenue_final": 0,
        },
    }
    res = validate_report_data(data)
    assert res["state"] == "VALIDATION_FAILED"
    assert res["can_generate"] is False
    ids = {r["validation_id"] for r in res["results"]}
    assert "AI_WEEK_IDENTICAL" in ids
    assert "REVENUE_ZERO_PLACEHOLDER" in ids


def test_validator_approves_valid_data():
    data = {
        "meta": {
            "hotel_name": "Test Hotel",
            "program_period": "Jan 1, 2026 – Dec 31, 2026",
            "baseline_date": "2026-01-01",
            "final_date": "2026-12-31",
            "ai_baseline_week": "2026-01-05",
            "ai_final_week": "2026-12-21",
        },
        "kpi_glance": {
            "organic_revenue_baseline": 38100,
            "organic_revenue_final": 39600,
        },
        "work_completed": {"pages": 10, "links": 5},
    }
    res = validate_report_data(data)
    assert res["state"] == "APPROVED_FOR_GENERATION"
    assert res["can_generate"] is True
