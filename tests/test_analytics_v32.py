from backend.analytics.seo_analytics import (
    compare_periods,
    compute_ctr,
    compute_weighted_average_position,
)


def test_compute_ctr_and_zero_impressions():
    assert compute_ctr(410, 9200) == 4.46
    assert compute_ctr(10, 0) is None
    assert compute_ctr(None, 100) is None


def test_weighted_average_position():
    rows = [
        {"position": 1.0, "impressions": 900},
        {"position": 11.0, "impressions": 100},
    ]
    assert compute_weighted_average_position(rows) == 2.0
    assert compute_weighted_average_position([]) is None


def test_compare_periods():
    res = compare_periods(
        {"organic_traffic": 7400, "backlinks": 0},
        {"organic_traffic": 8300, "backlinks": 120},
    )
    assert res["organic_traffic"]["pct_change"] == 12.16
    assert res["backlinks"]["status"] == "DIVISION_BY_ZERO"
