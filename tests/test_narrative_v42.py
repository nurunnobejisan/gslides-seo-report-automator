from backend.intelligence.executive_summary import build_executive_summary
from backend.intelligence.narrative_engine import generate_narrative


def test_narrative_never_claims_growth_on_decline():
    payload = {
        "meta": {"hotel_short": "Test Hotel"},
        "kpi_glance": {
            "organic_traffic_baseline": 7300,
            "organic_traffic_final": 6200,
            "ai_visibility_baseline": 50,
            "ai_visibility_final": 40,
        },
    }
    res = generate_narrative(payload)
    assert "down" in res["headline"]
    assert "up" not in res["headline"]
    assert len(res["risks"]) == 2


def test_executive_summary_structure():
    payload = {
        "meta": {
            "hotel_name": "Test Hotel",
            "program_period": "2026-01-01 to 2026-12-31",
            "baseline_date": "2026-01-01",
            "final_date": "2026-12-31",
        },
        "kpi_glance": {
            "organic_traffic_baseline": 7400,
            "organic_traffic_final": 8300,
        },
    }
    summary = build_executive_summary(payload)
    assert summary["validation_state"] == "APPROVED_FOR_GENERATION"
    assert "up" in summary["narrative"]["headline"]
