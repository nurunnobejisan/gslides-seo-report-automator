from backend.analytics.report_calculator import (
    audit_deck_calculations,
    format_delta_badge,
    reconcile_keyword_buckets,
    reconcile_work_completed,
)
from backend.api.server import handle_api_request
from backend.reporting.template_intelligence import (
    list_templates,
    remap_scoped_ops_to_deck,
    resolve_slide_roles_from_texts,
)


def test_dynamic_slide_role_resolver_for_custom_ids():
    # Mirrors non-p1..p16 random IDs observed in Ross Bridge / The Nines / Hotel Fauchère / Moxy Denver
    slide_texts = {
        "h2758764_0_1": "BRAND.COM · Renaissance\nTest Resort",
        "h2758764_0_2": "FINAL AT A GLANCE\nKPIs",
        "h2758764_0_5": "KEYWORD PORTFOLIO\nRanking keywords",
        "h2758764_0_6a": "YOUR TRACKED KEYWORDS\n#1-10",
        "h2758764_0_6b": "YOUR TRACKED KEYWORDS\n#11-20",
        "h2758764_0_10": "AI VISIBILITY\nScore",
        "h2758764_0_11": "AI VISIBILITY BY TOPIC\nTopics",
        "h2758764_0_13": "WORK COMPLETED\nTotals",
        "h2758764_0_16": "APPENDIX A2\nData sources",
    }
    roles = resolve_slide_roles_from_texts(slide_texts)
    assert roles["glance"] == ["h2758764_0_2"]
    assert roles["keyword_portfolio"] == ["h2758764_0_5"]
    assert roles["tracked_keywords"] == ["h2758764_0_6a", "h2758764_0_6b"]
    assert roles["ai_visibility"] == ["h2758764_0_10"]
    assert roles["ai_topics"] == ["h2758764_0_11"]
    assert roles["appendix_a2"] == ["h2758764_0_16"]

    ops = [
        {"find": "Baseline 96", "replace": "Baseline 87", "pages": ["p5"]},
        {"find": "199", "replace": "N/A", "pages": ["p13"]},
        {"find": "Global dummy", "replace": "Clean"},
    ]
    remapped = remap_scoped_ops_to_deck(ops, slide_texts)
    assert remapped[0]["pages"] == ["h2758764_0_5"]
    assert remapped[1]["pages"] == ["h2758764_0_13"]
    assert "pages" not in remapped[2]
    assert any(t["template_id"] == "standard_17_split_keywords" for t in list_templates())


def test_canonical_badge_and_reconciliation_rules():
    # Decline never gets green up arrow (prevents La Jolla vanity Traffic Cost bug)
    dec = format_delta_badge(13100, 5900, mode="pct", decimals=1)
    assert dec["symbol"] == "▼" and dec["direction"] == "down" and "−55.0%" in dec["text"]

    # Within ±5% must be ● neutral (prevents The Nines / Fauchère / Moxy Denver bug)
    neut_pct = format_delta_badge(75, 73, mode="pct", decimals=1)
    assert neut_pct["symbol"] == "●" and neut_pct["direction"] == "neutral"

    # Within ±2 pts must be ● neutral, zero never formatted as -0 pts
    neut_pts = format_delta_badge(44.0, 44.0, mode="pts", decimals=1)
    assert neut_pts["symbol"] == "●" and "-0" not in neut_pts["text"] and "−0" not in neut_pts["text"]

    # Bucket single source of truth
    kb = reconcile_keyword_buckets({"1_3": 89, "4_10": 184, "11_20": 225, "21_100": 851})
    assert kb["top_10"] == 273 and kb["total"] == 1349

    # Work completed triple match
    wc = reconcile_work_completed({"Pages": 14, "Links": 38, "Fixes": 11})
    assert wc["table_total"] == 63 and "63 optimizations" in wc["headline_text"]


def test_audit_deck_calculations_catches_real_reference_defects():
    sample_bad_deck = """--- Slide 2 (p2) ---
FINAL AT A GLANCE
Traffic Cost $5.9K ▲ +$7.2K (+55%)  ▲ +0.9k(-12.2%)
Organic revenue $00
Ranking keywords
484
Keywords in top 10
606
--- Slide 5 (p5) ---
KEYWORD PORTFOLIO
▼ -3%
281 + 324 + 111 + 684 = 1,400
--- Slide 12 (p12) ---
SHARE OF VOICE IN COMP SET
1\tHotel A\t66%\t59%\t−7 pts
2\tHotel B\t17%\t20%\t+3 pts
3\tHotel C\t14%\t13%\t−1 pts
4\tHotel D\t1%\t6%\t+5 pts
--- Slide 13 (p13) ---
WORK COMPLETED
571 optimizations delivered over 12 months
Pages optimized\t500
Links secured\t74
All work, total\t574
--- Slide 16 (p16) ---
APPENDIX A2
AI week\tSeptember 07, 2026\tSeptember 07, 2026
[insert of VERY short analysis]
"""
    res = audit_deck_calculations(sample_bad_deck)
    codes = {i["code"] for i in res["issues"]}
    assert res["passed"] is False
    for expected in [
        "ZERO_DOLLAR_TYPO",
        "UNREPLACED_PLACEHOLDER",
        "SIGN_DIRECTION_CONFLICT",
        "NEUTRAL_THRESHOLD_VIOLATION",
        "CROSS_SLIDE_TOTAL_KW_MISMATCH",
        "CROSS_SLIDE_TOP10_MISMATCH",
        "WORK_COMPLETED_MISMATCH",
        "SOV_SUM_DRIFT",
        "IDENTICAL_AI_WEEKS",
    ]:
        assert expected in codes, f"Expected defect {expected} not caught; got {codes}"


def test_api_audit_calculations_endpoint():
    s, body = handle_api_request(
        "POST",
        "/api/audit-calculations",
        {"deck_text": "--- Slide 2 ---\nRevenue $00\n"},
    )
    assert s == 200
    assert body["passed"] is False
    assert body["critical_count"] == 1
