from cross_slide_validator import check_slide_texts


def test_detects_audit_regression_issues():
    slides = {
        "p2": "Organic revenue / month\n$00\nAI visibility\n79.%\nEXAMPLE · DUMMY DATA",
        "p3": "▲ +0.9k(-12.2%)",
        "p12": "Hotel Heron\t14%\t13%\t-0 pts",
        "p13": "118 optimizations delivered over 12 months\nAll work, total\t153",
    }
    issues = check_slide_texts(slides)
    ids = {i["issue_id"] for i in issues}
    assert "MISSING_REVENUE_ZERO_DOLLAR" in ids
    assert "MALFORMED_PERCENTAGE" in ids
    assert "UNREPLACED_PLACEHOLDER" in ids
    assert "CONTRADICTORY_DIRECTION_BADGE" in ids
    assert "NEGATIVE_ZERO_PTS" in ids
    assert "WORK_TOTAL_HEADLINE_MISMATCH" in ids
