from backend.analytics.ai_visibility import (
    compute_percentage_point_change,
    compute_weighted_visibility,
)
from backend.analytics.keyword_intelligence import classify_keyword_movement
from backend.analytics.link_authority import compute_net_domain_growth, summarize_link_authority


def test_weighted_ai_visibility_and_pct_points():
    rows = [
        {"prompt_count": 30, "visibility": 40.0},
        {"prompt_count": 10, "visibility": 80.0},
    ]
    assert compute_weighted_visibility(rows) == 50.0
    assert compute_weighted_visibility([]) is None
    assert compute_percentage_point_change(50.0, 20.0) == -30.0
    assert compute_percentage_point_change(None, 20.0) is None


def test_link_authority_helpers():
    assert compute_net_domain_growth(18, 5) == 13
    assert compute_net_domain_growth(None, 5) is None
    summary = summarize_link_authority(
        ref_domains_baseline=186,
        ref_domains_final=241,
        backlinks_baseline=4800,
        backlinks_final=4400,
        relevant_pct_baseline=50.0,
        relevant_pct_final=62.5,
    )
    assert summary["referring_domains"]["pct_change"] == 29.57
    assert summary["backlinks"]["pct_change"] == -8.33
    assert summary["relevant_share_pts_change"] == 12.5


def test_keyword_movement_classification():
    rows = [
        {"keyword": "a", "baseline_position": 20, "final_position": 8},    # improved
        {"keyword": "b", "baseline_position": 5, "final_position": 12},    # declined
        {"keyword": "c", "baseline_position": 10, "final_position": 10},   # unchanged
        {"keyword": "d", "baseline_position": None, "final_position": 15}, # new
        {"keyword": "e", "baseline_position": 14, "final_position": None}, # lost
        {"keyword": "f", "baseline_position": None, "final_position": None}, # missing
    ]
    res = classify_keyword_movement(rows)
    assert res == {
        "total_records": 6,
        "improved": 1,
        "declined": 1,
        "unchanged": 1,
        "new": 1,
        "lost": 1,
        "missing": 1,
    }
