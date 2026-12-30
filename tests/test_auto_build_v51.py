from auto_build_report import build_exact_replacements, extract_screaming_frog


def test_auto_build_replacements_and_sf(tmp_path):
    sf_csv = tmp_path / "internal_all.csv"
    sf_csv.write_text(
        "Address,Content Type,Indexability\n"
        "https://example.com/,text/html; charset=utf-8,Indexable\n"
        "https://example.com/old,text/html,Non-Indexable\n"
        "https://example.com/a.png,image/png,Indexable\n",
        encoding="utf-8",
    )
    sf = extract_screaming_frog(sf_csv)
    assert sf["total_urls"] == 3
    assert sf["html_urls"] == 2
    assert sf["indexable_html"] == 1

    rep = build_exact_replacements(
        client="Sample Hotel",
        domain="samplehotel.com",
        brand="TEST BRAND",
        trend={"traffic_baseline": 7806, "traffic_final": 4299},
        pos={
            "organic_total_final": 1349,
            "organic_total_prev": 1316,
            "top10_final": 273,
            "top10_prev": 269,
            "final_buckets": {"1_3": 89, "4_10": 184, "11_20": 225, "21_100": 851},
            "prev_buckets": {"1_3": 87, "4_10": 182, "11_20": 218, "21_100": 829},
            "top_10_keywords": [{"keyword": "sample hotel"}],
        },
        bl={"ref_domains": 2696, "backlinks": 3866},
        gsc={"baseline_clicks": 431, "final_clicks": 498},
        sf=sf,
        audit={"site_health_pct": 92, "broken": 0},
        ai_pdf={"ai_visibility": 18, "ai_mentions": 195, "ai_cited_pages": 24},
    )
    assert rep["SHERATON FORT WORTH DOWNTOWN HOTEL"] == "Sample Hotel"
    assert rep["4.1K"] == "4.3K"
    assert rep["241"] == "2,696"
    assert rep["34%"] == "18%"
    assert rep["$39.6K"] == "N/A"  # Missing revenue never fabricated
