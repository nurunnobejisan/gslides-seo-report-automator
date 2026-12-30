from backend.analytics.report_calculator import audit_deck_calculations, reconcile_keyword_buckets


def test_reconcile_keyword_buckets_with_serp_features():
    # Matches Coachman Hotel (#2): 51 + 133 + 111 + 382 = 677 ranked + 71 SERP features = 748
    rec = reconcile_keyword_buckets(
        {"1_3": 51, "4_10": 133, "11_20": 111, "21_100": 382},
        serp_features=71,
    )
    assert rec["ranked_total"] == 677
    assert rec["top_10"] == 184
    assert rec["serp_features"] == 71
    assert rec["total"] == 748


def test_audit_accepts_valid_serp_features_and_flags_bad_serp_sum():
    valid_deck = """--- Slide 2 ---
FINAL AT A GLANCE
Ranking keywords
748
--- Slide 5 ---
KEYWORD PORTFOLIO
Final: 51 + 133 + 111 + 382 = 677 ranked positions, plus 71 SERP features = 748.
"""
    res_ok = audit_deck_calculations(valid_deck)
    assert res_ok["passed"] is True
    assert res_ok["critical_count"] == 0

    bad_deck = """--- Slide 2 ---
FINAL AT A GLANCE
Ranking keywords
750
--- Slide 5 ---
KEYWORD PORTFOLIO
Final: 51 + 133 + 111 + 382 = 677 ranked positions, plus 71 SERP features = 750.
"""
    res_bad = audit_deck_calculations(bad_deck)
    assert res_bad["passed"] is False
    assert any(i["code"] == "BUCKETS_SUM_MISMATCH" for i in res_bad["issues"])
