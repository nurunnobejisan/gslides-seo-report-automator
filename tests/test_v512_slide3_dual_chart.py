"""Tests for v5.12.0 Slide 3 dual-chart SEMrush trend visual with Baseline/Final markers."""

import io

from pptx import Presentation

from backend.reporting.pptx_exporter import build_pptx_bytes


def test_slide_3_renders_dual_charts_and_baseline_final_markers():
    months = [f"2025-{m:02d}" for m in range(1, 13)] + [f"2026-{m:02d}" for m in range(1, 13)]
    extracted = {
        "trend": {
            "source": "overview-trend.xlsx",
            "baseline_month": "2026-01",
            "final_month": "2026-12",
            "months": months,
            "baseline_idx": 12,
            "final_idx": 23,
            "traffic_baseline": 7806,
            "traffic_final": 4299,
            "keywords_baseline": 2018,
            "keywords_final": 1615,
            "traffic_series": [4000 + i * 120 for i in range(24)],
            "kw_buckets_series": {
                "top_3": [50 + i for i in range(24)],
                "4_10": [120 + i for i in range(24)],
                "11_20": [160 + i for i in range(24)],
                "21_50": [220 + i for i in range(24)],
                "51_100": [280 + i for i in range(24)],
                "serp_features": [90 + i for i in range(24)],
            },
        },
        "gsc": {"source": "Search Performance.xlsx", "baseline_clicks": 367, "final_clicks": 498},
    }
    raw, count, _ = build_pptx_bytes(client="Hotel La Jolla", domain="hotellajolla.com", extracted=extracted)
    assert count == 15

    prs = Presentation(io.BytesIO(raw))
    s3 = prs.slides[2]
    charts = [sh for sh in s3.shapes if sh.has_chart]
    assert len(charts) == 2

    all_text = " ".join(sh.text for sh in s3.shapes if sh.has_text_frame)
    assert "Organic Keywords Trend" in all_text
    assert "Estimated Traffic Trend" in all_text
    assert "Baseline" in all_text
    assert "Final" in all_text
    assert "WHAT THE DATA SHOWS" in all_text
    assert "WHAT DOES THE DATA MEAN" in all_text
    assert "Brand keywords:" in all_text
    assert "Non-brand keywords:" in all_text
