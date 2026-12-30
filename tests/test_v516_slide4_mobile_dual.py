"""Tests for v5.16.0 Slide 4 Mobile dual-chart SEMrush trend visual."""

import io

from pptx import Presentation

from backend.reporting.pptx_exporter import build_pptx_bytes


def test_slide_4_renders_dual_mobile_charts_when_mobile_trend_provided():
    months = [f"2025-{m:02d}" for m in range(1, 13)] + [f"2026-{m:02d}" for m in range(1, 13)]
    extracted = {
        "mobile_trend": {
            "source": "overview-trend-mobile.xlsx",
            "baseline_idx": 11,
            "final_idx": 23,
            "months": months,
            "traffic_baseline": 2000,
            "traffic_final": 2240,
            "traffic_series": [100 * i for i in range(24)],
            "kw_buckets_series": {
                "top_3": [i for i in range(24)],
                "4_10": [2 + i for i in range(24)],
                "11_20": [4 + i for i in range(24)],
                "serp_features": [1 + i for i in range(24)],
            },
        }
    }
    raw, count, _ = build_pptx_bytes(client="Hotel La Jolla", domain="hotellajolla.com", extracted=extracted)
    assert count == 15
    s4 = Presentation(io.BytesIO(raw)).slides[3]
    charts = [sh for sh in s4.shapes if sh.has_chart]
    assert len(charts) == 2
    txt = " ".join(sh.text for sh in s4.shapes if sh.has_text_frame)
    assert "Estimated Traffic Trend" in txt
    assert "Organic Keywords Trend" in txt
    assert "Baseline" in txt and "Final" in txt
    assert "up 12.0%" in txt


def test_slide_4_stays_not_available_without_mobile_export():
    raw, _, _ = build_pptx_bytes(client="Hotel La Jolla", domain="hotellajolla.com", extracted={})
    s4 = Presentation(io.BytesIO(raw)).slides[3]
    txt = " ".join(sh.text for sh in s4.shapes if sh.has_text_frame)
    assert "NOT AVAILABLE" in txt
    assert len([sh for sh in s4.shapes if sh.has_chart]) == 0
