import base64

from auto_build_report import build_scoped_replacements, extract_domain_overview_pdf
from backend.api.server import handle_api_request
from backend.integrations.google_slides_adapter import build_batch_update_requests


def test_scoped_replacements_eliminate_collisions_and_dummy_leaks():
    ops = build_scoped_replacements(
        client="Hotel La Jolla",
        domain="hotellajolla.com",
        brand="CURIO COLLECTION BY HILTON",
        trend={
            "baseline_month": "2025-12",
            "final_month": "2026-12",
            "traffic_baseline": 7806,
            "traffic_final": 4299,
        },
        pos={
            "organic_total_final": 1349,
            "organic_total_prev": 1316,
            "top10_final": 273,
            "top10_prev": 269,
            "final_buckets": {"1_3": 89, "4_10": 184, "11_20": 225, "21_100": 851},
            "prev_buckets": {"1_3": 87, "4_10": 182, "11_20": 218, "21_100": 829},
            "top_10_keywords": [{"keyword": "hotel la jolla shores"}],
        },
        bl={"ref_domains": 2696, "backlinks": 3866},
        gsc={"baseline_clicks": 367, "final_clicks": 498},
        sf={"total_urls": 123, "html_urls": 26, "indexable_html": 23},
        audit={"site_health_pct": 92, "broken": 0},
        ai_pdf={
            "ai_visibility": 18,
            "ai_mentions": 195,
            "ai_cited_pages": 24,
            "authority_score": 28,
            "authority_label": "Good",
        },
    )

    finds = {o["find"]: o for o in ops}
    # Never emit unscoped bare "96", "71", or "64" across the whole deck
    assert "96" not in finds
    assert "71" in finds and finds["71"]["pages"] == ["p16"]
    assert "64" in finds and finds["64"]["pages"] == ["p16"]
    assert finds["Baseline 96"]["pages"] == ["p5"]
    assert finds["Baseline 96"]["replace"] == "Baseline 87"
    assert finds["92 / 100"]["replace"] == "28 / 100"
    assert finds["Above Average · 71"]["pages"] == ["p10"]
    assert "92% site health" not in finds["Above Average · 71"]["replace"]

    # Verify known Sheraton/Fort Worth/dummy leaks are explicitly cleared
    for needle in [
        "Omni Fort Worth",
        "fort worth stockyards hotels",
        "Google site: search of the marriott.com folder · no GA4",
        "199 optimizations delivered over 12 months",
        "31.4%",
        "22.8%",
        "▲ +23%",
        "▲ +27%",
        "Mobile estimated organic traffic is up 13% since project start",
        "The largest change was in Mar 2026, when the updated meetings & events page went live.",
        "Brand.com vs vanity site (A3) is left out: this hotel has only a brand.com site.",
    ]:
        assert needle in finds, f"Missing replacement for dummy string: {needle}"

    reqs = build_batch_update_requests({}, delete_ob_rules=False, scoped_ops=ops)
    scoped_reqs = [r for r in reqs if "pageObjectIds" in r["replaceAllText"]]
    assert len(scoped_reqs) > 40


def test_extract_domain_overview_pdf_platforms_and_authority(tmp_path):
    import fitz

    pdf_path = tmp_path / "sample_Domain Overview.pdf"
    doc = fitz.open()
    page = doc.new_page()
    lines = [
        "Domain Overview: example.com",
        "Dec 29, 2026",
        "18", "195", "24",
        "35", "8",
        "78", "14",
        "33", "1",
        "49", "6",
        "28",
        "Good",
        "4.3K", "0", "2.7K", "4%", "1.6K", "0", "3.9K",
    ]
    page.insert_text((72, 72), "\n".join(lines))
    doc.save(str(pdf_path))
    doc.close()

    parsed = extract_domain_overview_pdf(pdf_path)
    assert parsed["ai_visibility"] == 18
    assert parsed["ai_mentions"] == 195
    assert parsed["ai_cited_pages"] == 24
    assert parsed["authority_score"] == 28


def test_extract_file_accepts_screaming_frog_typo_filename():
    csv_bytes = b"Address,Content Type,Indexability\nhttps://example.com/,text/html,Indexable\n"
    s, res = handle_api_request(
        "POST",
        "/api/extract-file",
        {"name": "intsernal_all.csv", "content_b64": base64.b64encode(csv_bytes).decode("ascii")},
    )
    assert s == 200
    assert res["slot"] == "sf"
    assert res["data"]["indexable_html"] == 1
