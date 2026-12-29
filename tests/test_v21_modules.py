from ai_insight_validator import validate_insight
from historical_validator import validate_historical_series
from source_verifier import summarize_source_coverage, verify_metric_against_source


def test_source_verifier_states():
    ok = verify_metric_against_source(
        "organic_traffic",
        8300,
        source_record={
            "value": 8300,
            "original_source": "SEMrush",
            "source_reference": "export.csv",
            "reporting_period": "2026-12",
        },
    )
    assert ok.status == "VERIFIED"

    conflict = verify_metric_against_source(
        "organic_traffic",
        8300,
        source_record={"value": 7400, "original_source": "SEMrush"},
    )
    assert conflict.status == "SOURCE_CONFLICT"

    missing = verify_metric_against_source("organic_traffic", 8300, source_record=None)
    assert missing.status == "MISSING_SOURCE"

    ai = verify_metric_against_source(
        "predicted_traffic", 9000, data_class="AI-GENERATED INTERPRETATIONS"
    )
    assert ai.status == "AI_UNVERIFIED"

    summary = summarize_source_coverage([ok, conflict, missing, ai])
    assert summary["total_metrics"] == 4
    assert summary["verified"] == 1
    assert summary["conflicts"] == 1
    assert summary["source_coverage_pct"] == 25.0


def test_ai_insight_validator():
    bad = validate_insight(
        "i1",
        "Organic traffic grew significantly this year.",
        ["desktop_traffic"],
        {"desktop_traffic": "down"},
    )
    assert bad["status"] == "FAIL"

    no_cite = validate_insight("i2", "Traffic grew.", [], {"desktop_traffic": "up"})
    assert no_cite["status"] == "FAIL"

    good = validate_insight(
        "i3",
        "Organic traffic grew steadily.",
        ["desktop_traffic"],
        {"desktop_traffic": "up"},
    )
    assert good["status"] == "PASS"


def test_historical_validator_flags_duplicates_and_spikes():
    series = [
        {"period": "2026-01", "value": 1000},
        {"period": "2026-02", "value": 1800},  # +80% spike
        {"period": "2026-02", "value": 1800},  # duplicate
    ]
    res = validate_historical_series(series, unusual_change_pct=50.0)
    ids = {i["issue_id"] for i in res["issues"]}
    assert "UNUSUAL_MOVEMENT" in ids
    assert "DUPLICATE_PERIOD" in ids
