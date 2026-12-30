"""Tests for v5.17.0 real New & Lost Referring Domains by Month (AS 6+) extraction & chart."""

import io
from pathlib import Path

from pptx import Presentation

import auto_build_report as abr
from backend.reporting.pptx_exporter import build_pptx_bytes


def test_slide_8_renders_new_lost_ref_domains_chart():
    extracted = {
        "bl": {
            "source": "backlinks_refdomains.xlsx",
            "ref_domains": 2696,
            "backlinks": 3866,
            "new_lost_monthly": {
                "min_as": 6,
                "baseline_month": "2025-10",
                "baseline_count": 186,
                "months": ["2025-11", "2025-12", "2026-01", "2026-02"],
                "new": [6, 8, 7, 9],
                "lost": [3, 4, 4, 5],
            },
        }
    }
    raw, count, _ = build_pptx_bytes(client="Hotel La Jolla", domain="hotellajolla.com", extracted=extracted)
    assert count == 15
    s8 = Presentation(io.BytesIO(raw)).slides[7]
    charts = [sh for sh in s8.shapes if sh.has_chart]
    assert len(charts) == 1
    txt = " ".join(sh.text for sh in s8.shapes if sh.has_text_frame)
    assert "NEW & LOST REFERRING DOMAINS BY MONTH" in txt
    assert "AS 6+" in txt
    assert "186" in txt


def test_extract_backlinks_computes_monthly_new_and_lost_from_real_file():
    fp = Path("/Users/jisanjomadder/Downloads/hotellajolla.com-backlinks_refdomains.xlsx")
    if not fp.exists():
        return
    res = abr.extract_backlinks(fp)
    assert res["ref_domains"] > 0
    nl = res.get("new_lost_monthly")
    assert nl is not None
    assert nl["min_as"] == 6
    assert len(nl["months"]) == 12
    assert len(nl["new"]) == 12
    assert len(nl["lost"]) == 12
