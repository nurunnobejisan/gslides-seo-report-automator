"""Direct PowerPoint (.pptx) report generator using verified extracted SEO metrics.

Requires zero Google credentials and never fabricates missing data.
"""

from __future__ import annotations

import io
import re
from typing import Any, Dict, List

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

PURPLE = RGBColor(0x4B, 0x2E, 0x83)
ACCENT = RGBColor(0x65, 0x58, 0xD3)
DARK = RGBColor(0x18, 0x22, 0x30)
MUTED = RGBColor(0x64, 0x74, 0x8B)
BG = RGBColor(0xF7, 0xF8, 0xFC)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
BORDER = RGBColor(0xE6, 0xEA, 0xF0)
GREEN = RGBColor(0x16, 0xA3, 0x6A)
RED = RGBColor(0xDC, 0x55, 0x55)

NA = "NOT AVAILABLE"


def _fmt_num(val: Any) -> str:
    if val is None or val == "":
        return NA
    try:
        n = float(val)
        return f"{int(round(n)):,}" if n == int(round(n)) else f"{n:,.1f}"
    except (TypeError, ValueError):
        return str(val)


def _fmt_delta(base: Any, final: Any) -> tuple[str, RGBColor]:
    if base is None or final is None:
        return NA, MUTED
    try:
        b = float(base)
        f = float(final)
    except (TypeError, ValueError):
        return NA, MUTED
    diff = f - b
    sign = "+" if diff > 0 else ("-" if diff < 0 else "")
    color = GREEN if diff > 0 else (RED if diff < 0 else MUTED)
    pct_str = f" ({sign}{abs((diff / b) * 100):.1f}%)" if b != 0 else ""
    return f"{sign}{abs(int(round(diff))):,}{pct_str}", color


def _set_bg(slide: Any, color: RGBColor) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def _add_rect(slide: Any, x: float, y: float, w: float, h: float, fill: RGBColor, line: RGBColor | None = None) -> Any:
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    if line is not None:
        shape.line.color.rgb = line
        shape.line.width = Pt(1)
    else:
        shape.line.fill.background()
    try:
        shape.adjustments[0] = 0.04
    except Exception:
        pass
    try:
        shape.shadow.inherit = False
        spPr = shape._element.spPr
        for child in list(spPr):
            if child.tag.endswith("effectLst"):
                spPr.remove(child)
        from lxml import etree
        etree.SubElement(spPr, "{http://schemas.openxmlformats.org/drawingml/2006/main}effectLst")
    except Exception:
        pass
    return shape


def _add_text(
    slide: Any,
    x: float,
    y: float,
    w: float,
    h: float,
    text: str,
    *,
    size: int = 14,
    bold: bool = False,
    color: RGBColor = DARK,
    align: Any = PP_ALIGN.LEFT,
) -> Any:
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = str(text)
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    run.font.name = "Calibri"
    return box


def _add_header(slide: Any, kicker: str, title: str, footer: str) -> None:
    _set_bg(slide, BG)
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.1))
    bar.fill.solid()
    bar.fill.fore_color.rgb = PURPLE
    bar.line.fill.background()
    _add_text(slide, 0.7, 0.42, 8.5, 0.3, kicker.upper(), size=10, bold=True, color=ACCENT)
    _add_text(slide, 0.7, 0.72, 11.8, 0.6, title, size=26, bold=True, color=DARK)
    _add_text(slide, 0.7, 7.0, 11.8, 0.3, footer, size=9, color=MUTED)


def _add_kpi_card(
    slide: Any,
    x: float,
    y: float,
    w: float,
    h: float,
    label: str,
    value: str,
    sub: str,
    sub_color: RGBColor = MUTED,
) -> None:
    _add_rect(slide, x, y, w, h, WHITE, BORDER)
    _add_text(slide, x + 0.22, y + 0.18, w - 0.44, 0.28, label.upper(), size=9, bold=True, color=MUTED)
    is_na = value == NA
    val_size = 15 if (is_na and w < 3.5) else (20 if is_na else 24)
    _add_text(slide, x + 0.22, y + 0.52, w - 0.44, 0.5, value, size=val_size, bold=True, color=MUTED if is_na else DARK)
    _add_text(slide, x + 0.22, y + h - 0.42, w - 0.44, 0.3, sub, size=9 if w < 3.5 else 10, bold=True, color=sub_color)


def _slugify(name: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", (name or "client").strip()).strip("_").lower()
    return slug or "client"


def build_pptx_bytes(
    *,
    client: str,
    domain: str = "",
    brand: str = "",
    extracted: Dict[str, Any] | None = None,
) -> tuple[bytes, int, str]:
    """Generate a polished 16:9 widescreen .pptx deck strictly from extracted metrics."""
    ext = extracted if isinstance(extracted, dict) else {}
    trend = ext.get("trend") or {}
    pos = ext.get("pos") or {}
    bl = ext.get("bl") or {}
    gsc = ext.get("gsc") or {}
    sf = ext.get("sf") or {}
    ai_pdf = ext.get("ai_pdf") or {}
    audit = ext.get("audit") or {}

    client_label = (client or domain or "Client Property").strip()
    domain_label = (domain or "").strip() or "domain not specified"
    brand_label = (brand or "").strip() or "SEO & AI Visibility Report"
    footer = f"{client_label}  ·  {domain_label}  ·  Source-verified metrics only (missing items marked {NA})"

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # Slide 1: Cover
    s1 = prs.slides.add_slide(blank)
    _set_bg(s1, PURPLE)
    _add_rect(s1, 0.8, 1.35, 2.3, 0.42, ACCENT)
    _add_text(s1, 0.95, 1.43, 2.0, 0.28, "FINAL REPORT", size=11, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
    _add_text(s1, 0.8, 2.15, 11.5, 1.3, client_label, size=44, bold=True, color=WHITE)
    _add_text(s1, 0.8, 3.45, 11.5, 0.6, f"SEO & AI Visibility Analysis  ·  {domain_label}", size=20, color=RGBColor(0xE2, 0xDB, 0xFA))
    _add_text(s1, 0.8, 4.1, 11.5, 0.4, brand_label, size=13, color=RGBColor(0xC7, 0xBC, 0xF0))
    _add_text(s1, 0.8, 6.6, 11.5, 0.4, "Generated by GSlides SEO Report Automator  ·  Zero fabricated metrics", size=10, color=RGBColor(0xC7, 0xBC, 0xF0))

    # Slide 2: Executive KPI Snapshot
    s2 = prs.slides.add_slide(blank)
    _add_header(s2, "Executive Overview", "KPI Performance Snapshot", footer)
    t_delta, t_col = _fmt_delta(trend.get("traffic_baseline"), trend.get("traffic_final"))
    kw_delta, kw_col = _fmt_delta(pos.get("organic_total_prev"), pos.get("organic_total_final"))
    t10_delta, t10_col = _fmt_delta(pos.get("top10_prev"), pos.get("top10_final"))
    gsc_delta, gsc_col = _fmt_delta(gsc.get("baseline_clicks"), gsc.get("final_clicks"))

    kpis = [
        ("Est. Organic Traffic", _fmt_num(trend.get("traffic_final")), f"vs {_fmt_num(trend.get('traffic_baseline'))}  ·  {t_delta}", t_col),
        ("Ranking Keywords", _fmt_num(pos.get("organic_total_final")), f"vs {_fmt_num(pos.get('organic_total_prev'))}  ·  {kw_delta}", kw_col),
        ("Top 10 Keywords", _fmt_num(pos.get("top10_final")), f"vs {_fmt_num(pos.get('top10_prev'))}  ·  {t10_delta}", t10_col),
        ("GSC Organic Clicks", _fmt_num(gsc.get("final_clicks")), f"vs {_fmt_num(gsc.get('baseline_clicks'))}  ·  {gsc_delta}", gsc_col),
        ("Referring Domains", _fmt_num(bl.get("ref_domains")), "Snapshot export", MUTED),
        ("Backlinks", _fmt_num(bl.get("backlinks")), "Snapshot export", MUTED),
        ("Site Health", f"{audit['site_health_pct']}%" if audit.get("site_health_pct") is not None else NA, f"Broken: {_fmt_num(audit.get('broken'))}", MUTED),
        ("AI Visibility", f"{ai_pdf['ai_visibility']}%" if ai_pdf.get("ai_visibility") is not None else NA, f"Mentions: {_fmt_num(ai_pdf.get('ai_mentions'))}", MUTED),
    ]
    for i, (label, val, sub, col) in enumerate(kpis):
        row = i // 4
        c = i % 4
        _add_kpi_card(s2, 0.7 + c * 3.03, 1.7 + row * 2.15, 2.8, 1.8, label, val, sub, col)

    # Slide 3: Organic Traffic & Search Console
    s3 = prs.slides.add_slide(blank)
    _add_header(s3, "Traffic & Demand", "Organic Traffic & Search Console Performance", footer)
    _add_kpi_card(
        s3, 0.7, 1.75, 5.75, 2.1,
        f"SEMrush Organic Traffic ({trend.get('baseline_month') or 'Base'} → {trend.get('final_month') or 'Final'})",
        _fmt_num(trend.get("traffic_final")),
        f"Baseline: {_fmt_num(trend.get('traffic_baseline'))}   |   Change: {t_delta}",
        t_col,
    )
    _add_kpi_card(
        s3, 6.85, 1.75, 5.75, 2.1,
        f"GSC Clicks ({gsc.get('baseline_range') or 'Base'} → {gsc.get('final_range') or 'Final'})",
        _fmt_num(gsc.get("final_clicks")),
        f"Baseline: {_fmt_num(gsc.get('baseline_clicks'))}   |   Change: {gsc_delta}",
        gsc_col,
    )
    _add_kpi_card(s3, 0.7, 4.15, 5.75, 1.8, "Organic Revenue", NA, "Not provided in uploaded exports", MUTED)
    _add_kpi_card(s3, 6.85, 4.15, 5.75, 1.8, "Competitor Set Share of Voice", NA, "No competitor exports provided", MUTED)

    # Slide 4: Keyword Portfolio
    s4 = prs.slides.add_slide(blank)
    _add_header(s4, "Keyword Portfolio", "Ranking Distribution & Top Keywords", footer)
    fb = pos.get("final_buckets") or {}
    pb = pos.get("prev_buckets") or {}
    bucket_defs = [
        ("#1–3", ("1_3", "top3")),
        ("#4–10", ("4_10", "top4_10")),
        ("#11–20", ("11_20", "top11_20")),
        ("#21–100", ("21_100", "top21_100")),
    ]
    for i, (lbl, keys) in enumerate(bucket_defs):
        bval = next((fb.get(k) for k in keys if fb.get(k) is not None), None)
        pval = next((pb.get(k) for k in keys if pb.get(k) is not None), None)
        d_txt, d_col = _fmt_delta(pval, bval)
        _add_kpi_card(s4, 0.7 + i * 3.03, 1.65, 2.8, 1.65, f"Position {lbl}", _fmt_num(bval), f"Prev: {_fmt_num(pval)} · {d_txt}", d_col)

    top_kws: List[Any] = pos.get("top_10_keywords") or []
    _add_rect(s4, 0.7, 3.55, 11.9, 3.2, WHITE, BORDER)
    _add_text(s4, 0.95, 3.7, 11.4, 0.32, "Top Ranking Keywords (US Organic Export)", size=12, bold=True, color=DARK)
    if top_kws:
        rows_count = min(len(top_kws), 10) + 1
        tbl_shape = s4.shapes.add_table(rows_count, 4, Inches(0.95), Inches(4.08), Inches(11.4), Inches(2.5))
        tbl = tbl_shape.table
        tbl.columns[0].width = Inches(6.2)
        tbl.columns[1].width = Inches(2.0)
        tbl.columns[2].width = Inches(1.6)
        tbl.columns[3].width = Inches(1.6)
        headers = ["Keyword", "Search Volume", "Prev Pos", "Final Pos"]
        for c_idx, h_text in enumerate(headers):
            cell = tbl.cell(0, c_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = PURPLE
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if c_idx == 0 else PP_ALIGN.RIGHT
            r = p.add_run()
            r.text = h_text
            r.font.size = Pt(9)
            r.font.bold = True
            r.font.color.rgb = WHITE
            r.font.name = "Calibri"
        for r_idx, kw in enumerate(top_kws[:10], start=1):
            bg_c = WHITE if r_idx % 2 == 1 else BG
            if isinstance(kw, dict):
                vals = [
                    str(kw.get("keyword") or ""),
                    _fmt_num(kw.get("volume")),
                    f"#{kw['prev']}" if kw.get("prev") is not None else "—",
                    f"#{kw['final']}" if kw.get("final") is not None else (f"#{kw['position']}" if kw.get("position") is not None else "—"),
                ]
            else:
                vals = [str(kw), "—", "—", "—"]
            for c_idx, v_text in enumerate(vals):
                cell = tbl.cell(r_idx, c_idx)
                cell.fill.solid()
                cell.fill.fore_color.rgb = bg_c
                p = cell.text_frame.paragraphs[0]
                p.alignment = PP_ALIGN.LEFT if c_idx == 0 else PP_ALIGN.RIGHT
                r = p.add_run()
                r.text = v_text
                r.font.size = Pt(9)
                r.font.bold = c_idx == 3
                r.font.color.rgb = DARK
                r.font.name = "Calibri"
    else:
        _add_text(s4, 0.95, 4.4, 11.4, 0.8, f"{NA} — upload organic.Positions-us.xlsx to populate keyword rankings.", size=12, color=MUTED)

    # Slide 5: Link Authority, AI Visibility & Technical Health
    s5 = prs.slides.add_slide(blank)
    _add_header(s5, "Authority & Technical Health", "Backlinks, AI Visibility & Crawl Summary", footer)
    _add_kpi_card(s5, 0.7, 1.7, 3.8, 1.9, "Referring Domains", _fmt_num(bl.get("ref_domains")), f"Source: {bl.get('source') or NA}", MUTED)
    _add_kpi_card(s5, 4.75, 1.7, 3.8, 1.9, "Total Backlinks", _fmt_num(bl.get("backlinks")), f"Source: {bl.get('source') or NA}", MUTED)
    _add_kpi_card(
        s5, 8.8, 1.7, 3.8, 1.9,
        "AI Visibility",
        f"{ai_pdf['ai_visibility']}%" if ai_pdf.get("ai_visibility") is not None else NA,
        f"Mentions: {_fmt_num(ai_pdf.get('ai_mentions'))}  ·  Cited: {_fmt_num(ai_pdf.get('ai_cited_pages'))}",
        MUTED,
    )
    _add_kpi_card(
        s5, 0.7, 3.95, 3.8, 1.9,
        "Site Health Score",
        f"{audit['site_health_pct']}%" if audit.get("site_health_pct") is not None else NA,
        f"Broken pages: {_fmt_num(audit.get('broken'))}",
        MUTED,
    )
    _add_kpi_card(
        s5, 4.75, 3.95, 3.8, 1.9,
        "Indexable HTML URLs",
        _fmt_num(sf.get("indexable_html")),
        f"HTML URLs: {_fmt_num(sf.get('html_urls'))}",
        MUTED,
    )
    _add_kpi_card(
        s5, 8.8, 3.95, 3.8, 1.9,
        "Total Crawled URLs",
        _fmt_num(sf.get("total_urls")),
        f"Source: {sf.get('source') or NA}",
        MUTED,
    )

    # Slide 6: Sources & Data Provenance
    s6 = prs.slides.add_slide(blank)
    _add_header(s6, "Data Provenance", "Source Files & Completeness Notes", footer)
    _add_rect(s6, 0.7, 1.7, 11.9, 4.9, WHITE, BORDER)
    src_rows = [
        ("SEMrush Overview Trend", trend.get("source") or NA),
        ("SEMrush Organic Positions", pos.get("source") or NA),
        ("SEMrush Backlinks / Ref Domains", bl.get("source") or NA),
        ("Google Search Console Performance", gsc.get("source") or NA),
        ("Screaming Frog Crawl (internal_all.csv)", sf.get("source") or NA),
        ("Domain Overview PDF (AI Visibility)", ai_pdf.get("source") or NA),
        ("Technical Site Audit PDF", audit.get("source") or NA),
        ("Organic Revenue & Comp Set SoV", f"{NA} (add exports to include)"),
    ]
    y = 2.0
    for label, src in src_rows:
        _add_text(s6, 0.95, y, 4.6, 0.4, label, size=12, bold=True, color=DARK)
        _add_text(s6, 5.7, y, 6.6, 0.4, src, size=11, color=GREEN if not str(src).startswith(NA) else MUTED)
        y += 0.52

    buf = io.BytesIO()
    prs.save(buf)
    filename = f"{_slugify(client_label)}_seo_report.pptx"
    return buf.getvalue(), len(prs.slides), filename
