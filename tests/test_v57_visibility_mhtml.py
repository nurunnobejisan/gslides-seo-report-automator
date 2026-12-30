import base64
import io

from pptx import Presentation

from auto_build_report import build_scoped_replacements, extract_visibility_suite_html
from backend.api.server import handle_api_request
from backend.reporting.pptx_exporter import build_pptx_bytes

SAMPLE_VS_HTML = """
<html><body>
<div>Cogwheel Marketing</div>
<div>Hotel Test Resort</div>
<div>Dec 1 – 30, 2026</div>
<div>Visibility</div><div>81.00%</div><div>#1 of 4</div><div>+14.00pt</div>
<div>Share of Voice</div><div>i</div><div>59.97%</div><div>+3.28pt</div><div>63.11% citation share · 424 mentions</div>
<div>Prompt Wins</div><div>65.22%</div><div>30 Wins · 7 Ties · 9 Losses</div>
<div>Reputation &amp; Recs</div><div>66.16</div><div>-3.59 vs comp</div><div>25.50% rec</div>
<div>Sentiment by Platform</div>
<div>AI Mode</div><div>64.88</div><div>/</div><div>77.84</div>
<div>AI Overview</div><div>56.45</div><div>/</div><div>67.20</div>
<div>ChatGPT</div><div>79.38</div><div>/</div><div>73.91</div>
<div>Gemini</div><div>67.07</div><div>/</div><div>77.68</div>
<div>Prompts</div><div>50</div>
<div>Citations</div>
<div>1</div><div>Hotel Test Resort</div><div>You</div><div>hoteltest.com</div><div>81.00%</div><div>+14.00</div><div>59.97%</div><div>+3.28</div><div>424</div><div>78.00% answers</div><div>#6.89</div><div>25.50%</div><div>12</div><div>263</div><div>149</div><div>154</div>
<div>2</div><div>Rival Hotel</div><div>rival.com</div><div>53.50%</div><div>+2.00</div><div>30.27%</div><div>-5.56</div><div>214</div><div>51.00% answers</div><div>#5.09</div><div>14.50%</div><div>2</div><div>100</div><div>112</div><div>68</div>
<div>3</div><div>Harbor Suites</div><div>harbor.com</div><div>16.50%</div><div>+9.00</div><div>7.50%</div><div>+3.17</div><div>53</div><div>16.00% answers</div><div>#13.50</div><div>2.50%</div><div>2</div><div>30</div><div>21</div><div>14</div>
<div>4</div><div>Bay Inn</div><div>bayinn.com</div><div>7.50%</div><div>-0.50</div><div>2.26%</div><div>-0.89</div><div>16</div><div>5.00% answers</div><div>#9.13</div><div>1.50%</div><div>0</div><div>11</div><div>5</div><div>8</div>
</body></html>
"""


def test_extract_visibility_suite_html_full_competitors_and_sum():
    res = extract_visibility_suite_html(SAMPLE_VS_HTML, "Visibility Suite.mhtml")
    assert res["visibility_pct"] == 81.0
    assert res["visibility_rank"] == 1
    assert res["visibility_delta_pts"] == 14.0
    assert res["sov_pct"] == 59.97
    assert res["mentions"] == 424
    assert res["reputation_score"] == 66.16
    assert res["prompt_wins"] == 30
    assert len(res["competitors"]) == 4
    assert round(sum(c["sov_pct"] for c in res["competitors"]), 2) == 100.0
    assert res["sentiment_by_platform"]["ChatGPT"]["you"] == 79.38


def test_empty_spa_html_returns_honest_warning():
    spa = '<html><body><div id="root"></div><script src="/app.js"></script></body></html>'
    s, res = handle_api_request(
        "POST",
        "/api/extract-file",
        {"name": "Visibility Suite.html", "content_b64": base64.b64encode(spa.encode()).decode("ascii")},
    )
    assert s == 200
    assert res["slot"] == "vs_mhtml"
    assert res["data"]["empty_spa_shell"] is True


def test_vs_mhtml_populates_both_pptx_and_scoped_gslides():
    vs = extract_visibility_suite_html(SAMPLE_VS_HTML, "Visibility Suite.mhtml")
    raw, count, _ = build_pptx_bytes(
        client="Hotel Test Resort",
        domain="hoteltest.com",
        brand="CURIO",
        extracted={"vs_mhtml": vs},
    )
    assert count == 15
    prs = Presentation(io.BytesIO(raw))
    all_text = "\n".join(
        [sh.text for sl in prs.slides for sh in sl.shapes if sh.has_text_frame]
        + [c.text for sl in prs.slides for sh in sl.shapes if sh.has_table for r in sh.table.rows for c in r.cells]
    )
    assert "81.0%" in all_text
    assert "59.97%" in all_text
    assert "Rival Hotel" in all_text
    assert "66.16" in all_text
    assert "100.00%" in all_text
    # Native Share of Voice chart added on Slide 12
    assert any(sh.has_chart for sh in prs.slides[11].shapes)

    ops = build_scoped_replacements(
        client="Hotel Test Resort",
        domain="hoteltest.com",
        brand="CURIO",
        trend={}, pos={}, bl={}, gsc={}, sf={}, audit={}, ai_pdf={}, vs_mhtml=vs,
    )
    finds = {o["find"]: o["replace"] for o in ops}
    assert finds["34%"] == "81.0%"
    assert finds["Omni Fort Worth Hotel"] == "Rival Hotel"
    assert "59.97%" in finds["has 31.4% of AI share of voice, 1st of 4.  +8.6 pts since project start."]
