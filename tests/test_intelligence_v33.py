from backend.intelligence.opportunity_engine import detect_opportunities


def test_detect_opportunities_rules():
    opps = detect_opportunities(
        queries=[{"query": "fort worth hotel", "impressions": 2400, "ctr": 1.2}],
        keywords=[{"keyword": "downtown hotel", "position": 7}],
        traffic_pct_change=-15.1,
        backlinks_pct_change=-12.0,
    )
    cats = {o["category"] for o in opps}
    assert "CTR_OPTIMIZATION" in cats
    assert "STRIKING_DISTANCE_KEYWORD" in cats
    assert "TRAFFIC_DECLINE_ANOMALY" in cats
    assert "BACKLINK_DROP" in cats
    assert any(o["priority"] == "CRITICAL" for o in opps)


def test_no_fabricated_opportunities_on_empty_input():
    assert detect_opportunities() == []
