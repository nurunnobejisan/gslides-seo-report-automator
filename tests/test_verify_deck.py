from verify_deck import parse_slides_read_output, verify_presentation


def test_parse_and_verify_clean_deck():
    raw = (
        "--- Slide 1 (p1) ---\nThe Alexandrian\nFINAL REPORT\n"
        "--- Slide 2 (p2) ---\nAI visibility 79%\n"
        "--- Slide 14 (p13) ---\n153 optimizations delivered over 12 months\nAll work, total\t153\n"
    )
    parsed = parse_slides_read_output(raw)
    assert len(parsed) == 3
    res = verify_presentation("mock_id", raw_slides_text=raw)
    assert res["passed"] is True
    assert res["critical_issues"] == 0


def test_verify_blocks_broken_deck():
    raw = (
        "--- Slide 2 (p2) ---\n$00\n"
        "--- Slide 3 (p3) ---\n▲ +0.9k(-12.2%)\n"
    )
    res = verify_presentation("mock_id", raw_slides_text=raw)
    assert res["passed"] is False
    assert res["critical_issues"] == 2
