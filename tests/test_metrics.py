from metrics import (
    check_share_of_voice_totals,
    compute_change,
    format_compact_number,
    format_currency_compact,
    format_signed_pct,
    format_signed_pts,
    sum_work_completed,
)


def test_compute_change_desktop_audit_case():
    m = compute_change(7400, 8300)
    assert m.status == "OK"
    assert m.diff == 900.0
    assert m.pct_change == 12.16
    assert m.direction == "up"
    assert m.symbol == "▲"


def test_compute_change_mobile_audit_case():
    m = compute_change(7300, 6200)
    assert m.status == "OK"
    assert m.diff == -1100.0
    assert m.pct_change == -15.07
    assert m.direction == "down"
    assert m.symbol == "▼"


def test_compute_change_missing_and_div_by_zero():
    m_missing = compute_change(None, 500)
    assert m_missing.status == "NOT_AVAILABLE"
    assert m_missing.pct_change is None

    m_div0 = compute_change(0, 100)
    assert m_div0.status == "DIVISION_BY_ZERO"
    assert m_div0.pct_change is None


def test_format_helpers_prevent_negative_zero():
    assert format_signed_pts(-0.0) == "0 pts"
    assert format_signed_pct(-0.0, decimals=1) == "0.0%"
    assert format_currency_compact(None) == "NOT AVAILABLE"
    assert format_compact_number(14500) == "14.5K"


def test_sum_work_completed_audit_case():
    work = {
        "pages_optimized": 20,
        "titles_metas": 20,
        "headlines": 18,
        "copy": 18,
        "alt_text": 55,
        "internal_links": 0,
        "technical": 10,
        "links": 10,
        "pr": 2,
        "faq": 0,
        "gbp": 0,
    }
    assert sum_work_completed(work) == 153


def test_check_share_of_voice_totals_detects_98_pct():
    rows = [
        {"hotel": "A", "baseline_pct": 66, "final_pct": 59},
        {"hotel": "B", "baseline_pct": 17, "final_pct": 20},
        {"hotel": "C", "baseline_pct": 14, "final_pct": 13},
        {"hotel": "D", "baseline_pct": 1, "final_pct": 6},
    ]
    res = check_share_of_voice_totals(rows)
    assert res["baseline_sum"] == 98.0
    assert res["final_sum"] == 98.0
    assert res["baseline_ok"] is False
    assert res["final_ok"] is False
