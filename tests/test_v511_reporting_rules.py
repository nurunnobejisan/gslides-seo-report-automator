"""Tests for v5.11.0 canonical Hospitality SEO & AI reporting rules."""

from backend.analytics.reporting_rules import (
    compute_combined_traffic,
    compute_comp_set_traffic,
    find_sov_extremes,
    label_slr_baseline,
    preflight_check,
    sanitize_vanity_terminology,
)
from backend.api.server import handle_api_request


def test_vanity_terminology_replaces_independent_next_to_url():
    assert sanitize_vanity_terminology("Independent URL for hotel") == "Vanity URL for hotel"
    assert sanitize_vanity_terminology("Check independent link") == "Check Vanity link"
    assert sanitize_vanity_terminology("Independent analysis") == "Independent analysis"


def test_combined_traffic_and_comp_set_sums():
    tr = compute_combined_traffic(1000, 500, 1200, 600)
    assert tr["baseline"] == 1500.0
    assert tr["final"] == 1800.0
    assert tr["diff"] == 300.0
    assert round(tr["pct"], 2) == 20.0

    missing_tr = compute_combined_traffic(1000, None, 1200, 600)
    assert missing_tr["combined"] is None
    assert "mobile_baseline" in missing_tr["missing"]

    cs = compute_comp_set_traffic([1000, 2000, 3000], [1500, 2100, 3000])
    assert cs["baseline_sum"] == 6000.0
    assert cs["final_sum"] == 6600.0
    assert round(cs["pct"], 2) == 10.0


def test_sov_extremes_and_slr_new_label():
    comps = [
        {"brand": "A", "sov_delta_pts": 3.28},
        {"brand": "B", "sov_delta_pts": -5.56},
        {"brand": "C", "sov_delta_pts": 0.4},
    ]
    ex = find_sov_extremes(comps)
    assert ex["highest_gain"]["brand"] == "A"
    assert ex["highest_drop"]["brand"] == "B"

    assert label_slr_baseline(None) == "New"
    assert label_slr_baseline(0) == "New"
    assert label_slr_baseline(12) == 12


def test_preflight_check_flags_missing_slots():
    res = preflight_check({"trend": {"traffic_final": 100}})
    assert res["ready"] is False
    assert res["present"] == ["trend"]
    assert res["missing_count"] == 5


def test_reporting_rules_endpoint():
    status, body = handle_api_request("GET", "/api/reporting-rules")
    assert status == 200
    assert body["prompt_update_reference_date"] == "November 20"
    assert body["terminology"]["replacement"] == "Vanity"
