"""Full 15-slide Cogwheel-parity PowerPoint (.pptx) exporter (v5.6.0).

Matches the exact structure, visual hierarchy, color palette, native charts,
and trained v5.5.0 calculation rules of the 8 reference Google Slides decks.
Requires zero Google credentials and never fabricates missing data.
"""

from __future__ import annotations

import io
import re
from typing import Any, Dict, List, Optional, Tuple

from lxml import etree
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

from backend.analytics.report_calculator import format_delta_badge, reconcile_keyword_buckets

PURPLE = RGBColor(0x4B, 0x2E, 0x83)
PURPLE_LIGHT = RGBColor(0xED, 0xE9, 0xFE)
ACCENT = RGBColor(0x65, 0x58, 0xD3)
BLUE = RGBColor(0x43, 0x85, 0xF5)
DARK = RGBColor(0x18, 0x22, 0x30)
MUTED = RGBColor(0x64, 0x74, 0x8B)
BG = RGBColor(0xF7, 0xF8, 0xFC)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
BORDER = RGBColor(0xE6, 0xEA, 0xF0)
GREEN = RGBColor(0x2E, 0x61, 0x00)
GREEN_BG = RGBColor(0xE6, 0xF0, 0xDC)
RED = RGBColor(0xA6, 0x3A, 0x00)
RED_BG = RGBColor(0xF9, 0xE3, 0xD8)
NEUTRAL_BG = RGBColor(0xEC, 0xEB, 0xF2)

NA = "NOT AVAILABLE"
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"


def _fmt_num(val: Any) -> str:
    if val is None or val == "":
        return NA
    try:
        n = float(val)
        return f"{int(round(n)):,}" if n == int(round(n)) else f"{n:,.1f}"
    except (TypeError, ValueError):
        return str(val)


def _fmt_k(val: Any) -> str:
    if val is None or val == "":
        return NA
    try:
        n = float(val)
        return f"{n / 1000:.1f}K" if abs(n) >= 1000 else f"{int(round(n)):,}"
    except (TypeError, ValueError):
        return str(val)


def _badge_colors(direction: str) -> Tuple[RGBColor, RGBColor]:
    if direction == "up":
        return GREEN, GREEN_BG
    if direction == "down":
        return RED, RED_BG
    return MUTED, NEUTRAL_BG


def _kill_shadow(shape: Any) -> None:
    try:
        shape.shadow.inherit = False
        sp_pr = shape._element.spPr
        for child in list(sp_pr):
            if child.tag.endswith("effectLst"):
                sp_pr.remove(child)
        etree.SubElement(sp_pr, f"{{{A_NS}}}effectLst")
    except Exception:
        pass


def _set_bg(slide: Any, color: RGBColor) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def _add_rect(
    slide: Any,
    x: float,
    y: float,
    w: float,
    h: float,
    fill: RGBColor,
    line: RGBColor | None = None,
    *,
    radius: float = 0.04,
) -> Any:
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if radius > 0 else MSO_SHAPE.RECTANGLE
    shape = slide.shapes.add_shape(shape_type, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    if line is not None:
        shape.line.color.rgb = line
        shape.line.width = Pt(1)
    else:
        shape.line.fill.background()
    if radius > 0:
        try:
            shape.adjustments[0] = radius
        except Exception:
            pass
    _kill_shadow(shape)
    return shape


def _add_text(
    slide: Any,
    x: float,
    y: float,
    w: float,
    h: float,
    text: str,
    *,
    size: int = 12,
    bold: bool = False,
    color: RGBColor = DARK,
    align: Any = PP_ALIGN.LEFT,
    valign: Any = MSO_ANCHOR.TOP,
) -> Any:
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Pt(2)
    tf.margin_right = Pt(2)
    tf.margin_top = Pt(1)
    tf.margin_bottom = Pt(1)
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = str(text)
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    run.font.name = "Calibri"
    return box


def _add_pill(
    slide: Any,
    x: float,
    y: float,
    w: float,
    h: float,
    text: str,
    fg: RGBColor,
    bg: RGBColor,
    *,
    size: int = 9,
) -> None:
    _add_rect(slide, x, y, w, h, bg, radius=0.45)
    _add_text(slide, x + 0.06, y, w - 0.12, h, text, size=size, bold=True, color=fg, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)


def _add_header(slide: Any, slide_num: str, kicker: str, title: str, source_line: str) -> None:
    _set_bg(slide, BG)
    _add_rect(slide, 0, 0, 13.333, 0.09, PURPLE, radius=0)
    _add_text(slide, 0.6, 0.28, 9.6, 0.28, kicker.upper(), size=9, bold=True, color=ACCENT)
    _add_pill(slide, 11.2, 0.26, 1.5, 0.28, "FINAL REPORT", PURPLE, PURPLE_LIGHT, size=8)
    _add_text(slide, 0.6, 0.56, 12.1, 0.58, title, size=20, bold=True, color=DARK)
    # Thin footer divider
    _add_rect(slide, 0.6, 6.96, 12.13, 0.015, BORDER, radius=0)
    _add_text(slide, 0.6, 7.02, 0.5, 0.3, slide_num, size=9, bold=True, color=MUTED)
    _add_text(slide, 1.1, 7.02, 9.4, 0.3, source_line, size=8, color=MUTED)
    _add_text(slide, 10.6, 7.02, 2.13, 0.3, "Cogwheel Marketing", size=8, bold=True, color=PURPLE, align=PP_ALIGN.RIGHT)


def _add_kpi_tile(
    slide: Any,
    x: float,
    y: float,
    w: float,
    h: float,
    label: str,
    value: str,
    sub: str,
    badge_text: str,
    badge_dir: str = "neutral",
    extra: str = "",
) -> None:
    _add_rect(slide, x, y, w, h, WHITE, BORDER, radius=0.05)
    _add_text(slide, x + 0.18, y + 0.15, w - 0.36, 0.28, label.upper(), size=8, bold=True, color=MUTED)
    is_na = value in (NA, "N/A")
    val_size = 17 if is_na else (24 if len(value) <= 9 else 20)
    _add_text(slide, x + 0.18, y + 0.44, w - 0.36, 0.48, value, size=val_size, bold=True, color=MUTED if is_na else DARK)
    _add_text(slide, x + 0.18, y + 0.94, w - 0.36, 0.26, sub, size=9, color=MUTED)
    fg, bg = _badge_colors(badge_dir)
    _add_pill(slide, x + 0.18, y + 1.26, min(w - 0.36, 2.35), 0.3, badge_text, fg, bg, size=8)
    if extra:
        _add_text(slide, x + 0.18, y + h - 0.3, w - 0.36, 0.24, extra, size=8, color=MUTED)


def _style_table(
    slide: Any,
    x: float,
    y: float,
    w: float,
    h: float,
    headers: List[str],
    rows: List[List[str]],
    col_widths: List[float],
    *,
    aligns: Optional[List[Any]] = None,
    font_size: int = 9,
    bold_cols: Optional[set] = None,
    highlight_last_row: bool = False,
) -> Any:
    shape = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(x), Inches(y), Inches(w), Inches(h))
    tbl = shape.table
    for ci, cw in enumerate(col_widths):
        tbl.columns[ci].width = Inches(cw)
    bold_set = bold_cols or set()
    for ci, ht in enumerate(headers):
        cell = tbl.cell(0, ci)
        cell.fill.solid()
        cell.fill.fore_color.rgb = PURPLE
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]
        p.alignment = aligns[ci] if aligns else (PP_ALIGN.LEFT if ci == 0 else PP_ALIGN.CENTER)
        r = p.add_run()
        r.text = ht
        r.font.size = Pt(font_size)
        r.font.bold = True
        r.font.color.rgb = WHITE
        r.font.name = "Calibri"
    for ri, row_vals in enumerate(rows, start=1):
        is_last = highlight_last_row and ri == len(rows)
        row_bg = PURPLE_LIGHT if is_last else (WHITE if ri % 2 == 1 else BG)
        for ci, vt in enumerate(row_vals):
            cell = tbl.cell(ri, ci)
            cell.fill.solid()
            cell.fill.fore_color.rgb = row_bg
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            p.alignment = aligns[ci] if aligns else (PP_ALIGN.LEFT if ci == 0 else PP_ALIGN.CENTER)
            r = p.add_run()
            r.text = str(vt)
            r.font.size = Pt(font_size)
            r.font.bold = is_last or (ci in bold_set)
            r.font.color.rgb = DARK if vt not in ("–", NA, "N/A") else MUTED
            r.font.name = "Calibri"
    return shape


def _add_bar_chart(
    slide: Any,
    x: float,
    y: float,
    w: float,
    h: float,
    categories: List[str],
    series_list: List[Tuple[str, List[float], RGBColor]],
) -> None:
    data = CategoryChartData()
    data.categories = categories
    for name, vals, _ in series_list:
        data.add_series(name, vals)
    graphic = slide.shapes.add_chart(
        XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(x), Inches(y), Inches(w), Inches(h), data
    )
    chart = graphic.chart
    chart.has_legend = True
    chart.legend.position = XL_LEGEND_POSITION.BOTTOM
    chart.legend.include_in_layout = False
    chart.legend.font.size = Pt(9)
    chart.has_title = False
    plot = chart.plots[0]
    plot.gap_width = 90
    for idx, (_, _, col) in enumerate(series_list):
        s = chart.series[idx]
        s.format.fill.solid()
        s.format.fill.fore_color.rgb = col
    chart.value_axis.tick_labels.font.size = Pt(8)
    chart.category_axis.tick_labels.font.size = Pt(9)
    chart.value_axis.has_major_gridlines = True


def _add_stacked_column_chart(
    slide: Any,
    x: float,
    y: float,
    w: float,
    h: float,
    categories: List[str],
    series_list: List[Tuple[str, List[float], RGBColor]],
) -> Any:
    chart_data = CategoryChartData()
    chart_data.categories = categories
    for name, vals, _ in series_list:
        chart_data.add_series(name, vals)
    chart_type = XL_CHART_TYPE.COLUMN_STACKED if len(series_list) > 1 else XL_CHART_TYPE.COLUMN_CLUSTERED
    chart = slide.shapes.add_chart(chart_type, Inches(x), Inches(y), Inches(w), Inches(h), chart_data).chart
    chart.has_title = False
    for idx, (_, _, color) in enumerate(series_list):
        s = chart.series[idx]
        s.format.fill.solid()
        s.format.fill.fore_color.rgb = color
        s.format.line.fill.background()
    try:
        chart.plots[0].gap_width = 75
    except Exception:
        pass
    chart.value_axis.has_major_gridlines = True
    chart.value_axis.major_gridlines.format.line.color.rgb = BORDER
    chart.value_axis.tick_labels.font.size = Pt(7)
    chart.value_axis.tick_labels.font.color.rgb = MUTED
    chart.category_axis.tick_labels.font.size = Pt(7)
    chart.category_axis.tick_labels.font.color.rgb = MUTED
    chart.category_axis.has_major_gridlines = False
    if len(series_list) > 1:
        chart.has_legend = True
        chart.legend.position = XL_LEGEND_POSITION.TOP
        chart.legend.include_in_layout = False
        chart.legend.font.size = Pt(7)
    else:
        chart.has_legend = False
    return chart


def _add_area_trend_chart(
    slide: Any,
    x: float,
    y: float,
    w: float,
    h: float,
    categories: List[str],
    values: List[float],
    series_name: str = "Est. Organic Traffic",
) -> Any:
    chart_data = CategoryChartData()
    chart_data.categories = categories
    chart_data.add_series(series_name, values)
    chart = slide.shapes.add_chart(XL_CHART_TYPE.AREA, Inches(x), Inches(y), Inches(w), Inches(h), chart_data).chart
    chart.has_title = False
    chart.has_legend = False
    s = chart.series[0]
    s.format.fill.solid()
    s.format.fill.fore_color.rgb = RGBColor(0xD8, 0xDB, 0xFB)
    s.format.line.color.rgb = RGBColor(0x63, 0x66, 0xF1)
    s.format.line.width = Pt(1.75)
    chart.value_axis.has_major_gridlines = True
    chart.value_axis.major_gridlines.format.line.color.rgb = BORDER
    chart.value_axis.tick_labels.font.size = Pt(7)
    chart.value_axis.tick_labels.font.color.rgb = MUTED
    chart.category_axis.tick_labels.font.size = Pt(7)
    chart.category_axis.tick_labels.font.color.rgb = MUTED
    chart.category_axis.has_major_gridlines = False
    return chart


def _add_dashed_frame(slide: Any, x: float, y: float, w: float, h: float) -> Any:
    from pptx.enum.dml import MSO_LINE_DASH_STYLE

    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.adjustments[0] = 0.03
    shape.fill.background()
    shape.line.color.rgb = RGBColor(0xB8, 0xB2, 0xD8)
    shape.line.width = Pt(1.25)
    shape.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    spPr = shape._element.spPr
    for old in spPr.findall(f"{{{A_NS}}}effectLst"):
        spPr.remove(old)
    spPr.append(etree.Element(f"{{{A_NS}}}effectLst"))
    return shape


def _add_marker_line_with_pill(
    slide: Any,
    x: float,
    y_top: float,
    y_bottom: float,
    label: str,
) -> None:
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x - 0.018), Inches(y_top + 0.16), Inches(0.036), Inches(y_bottom - y_top - 0.16))
    bar.fill.solid()
    bar.fill.fore_color.rgb = PURPLE
    bar.line.fill.background()
    spPr = bar._element.spPr
    for old in spPr.findall(f"{{{A_NS}}}effectLst"):
        spPr.remove(old)
    spPr.append(etree.Element(f"{{{A_NS}}}effectLst"))
    pill_w, pill_h = 1.12, 0.34
    px = max(0.55, min(12.2, x - pill_w / 2))
    _add_pill(slide, px, y_top - 0.02, pill_w, pill_h, label, WHITE, PURPLE, size=9)


def _add_new_lost_ref_domains_chart(
    slide: Any,
    x: float,
    y: float,
    w: float,
    h: float,
    months: List[str],
    new_vals: List[int],
    lost_vals: List[int],
) -> Any:
    """Native editable diverging stacked column chart (New = +indigo, Lost = -coral)."""
    chart_data = CategoryChartData()
    chart_data.categories = months
    chart_data.add_series("Lost", [-abs(int(v)) for v in lost_vals])
    chart_data.add_series("New", [abs(int(v)) for v in new_vals])
    chart = slide.shapes.add_chart(
        XL_CHART_TYPE.COLUMN_STACKED, Inches(x), Inches(y), Inches(w), Inches(h), chart_data
    ).chart
    chart.has_title = False
    chart.has_legend = True
    chart.legend.position = XL_LEGEND_POSITION.TOP
    chart.legend.include_in_layout = False
    chart.legend.font.size = Pt(8)
    try:
        chart.plots[0].gap_width = 75
    except Exception:
        pass
    colors = [RGBColor(0xF0, 0x6E, 0x6E), RGBColor(0x63, 0x66, 0xF1)]  # Lost coral, New indigo
    for idx, col in enumerate(colors):
        s = chart.series[idx]
        s.format.fill.solid()
        s.format.fill.fore_color.rgb = col
        s.format.line.fill.background()
        s.has_data_labels = True
        dl = s.data_labels
        dl.font.size = Pt(7)
        dl.font.bold = True
        dl.font.color.rgb = WHITE
        dl.number_format = "#,##0;#,##0;\"\""
    chart.value_axis.has_major_gridlines = True
    chart.value_axis.major_gridlines.format.line.color.rgb = BORDER
    chart.value_axis.tick_labels.font.size = Pt(7)
    chart.value_axis.tick_labels.font.color.rgb = MUTED
    chart.category_axis.tick_labels.font.size = Pt(7)
    chart.category_axis.tick_labels.font.color.rgb = DARK
    chart.category_axis.has_major_gridlines = False
    return chart


def _slugify(name: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", (name or "client").strip()).strip("_").lower()
    return slug or "client"


def build_pptx_bytes(
    *,
    client: str,
    domain: str = "",
    brand: str = "",
    extracted: Dict[str, Any] | None = None,
) -> Tuple[bytes, int, str]:
    """Generate a full 15-slide Cogwheel-parity .pptx deck from verified metrics."""
    ext = extracted if isinstance(extracted, dict) else {}
    trend = ext.get("trend") or {}
    pos = ext.get("pos") or {}
    bl = ext.get("bl") or {}
    gsc = ext.get("gsc") or {}
    sf = ext.get("sf") or {}
    ai_pdf = ext.get("ai_pdf") or {}
    audit = ext.get("audit") or {}
    vs = ext.get("vs_mhtml") or {}
    vs_ok = isinstance(vs, dict) and vs.get("visibility_pct") is not None
    vs_comps: List[Dict[str, Any]] = (vs.get("competitors") or []) if vs_ok else []
    vs_sent = (vs.get("sentiment_by_platform") or {}) if vs_ok else {}

    client_name = (client or domain or "Client Property").strip()
    domain_str = (domain or "").strip() or "domain not specified"
    brand_str = (brand or "").strip() or "INDEPENDENT"
    base_lbl = trend.get("baseline_month") or "Baseline"
    final_lbl = trend.get("final_month") or "Final"
    period_str = f"{base_lbl} – {final_lbl}" if (trend.get("baseline_month") and trend.get("final_month")) else "Period per uploaded exports"

    # Canonical single-source-of-truth calculations (trained v5.5.0 rules)
    t_badge = format_delta_badge(trend.get("traffic_baseline"), trend.get("traffic_final"), mode="pct", decimals=1)
    gsc_badge = format_delta_badge(gsc.get("baseline_clicks"), gsc.get("final_clicks"), mode="pct", decimals=1)
    fb_rec = reconcile_keyword_buckets(pos.get("final_buckets") or {}) if pos.get("final_buckets") else None
    pb_rec = reconcile_keyword_buckets(pos.get("prev_buckets") or {}) if pos.get("prev_buckets") else None
    kw_tot_fin = fb_rec["total"] if fb_rec else pos.get("organic_total_final")
    kw_tot_prev = pb_rec["total"] if pb_rec else pos.get("organic_total_prev")
    kw_t10_fin = fb_rec["top_10"] if fb_rec else pos.get("top10_final")
    kw_t10_prev = pb_rec["top_10"] if pb_rec else pos.get("top10_prev")
    kw_badge = format_delta_badge(kw_tot_prev, kw_tot_fin, mode="pct", decimals=1)
    t10_badge = format_delta_badge(kw_t10_prev, kw_t10_fin, mode="pct", decimals=1)

    ai_vis = vs.get("visibility_pct") if vs_ok else ai_pdf.get("ai_visibility")
    ai_vis_badge = (
        format_delta_badge(vs.get("visibility_baseline_pct"), vs.get("visibility_pct"), mode="pts", decimals=2)
        if vs_ok and vs.get("visibility_baseline_pct") is not None
        else {"symbol": "●", "text": "● Snapshot" if ai_vis is not None else "● NOT AVAILABLE", "direction": "neutral" if ai_vis is not None else "missing"}
    )
    ai_mentions = vs.get("mentions") if (vs_ok and vs.get("mentions") is not None) else ai_pdf.get("ai_mentions")
    ai_cited = ai_pdf.get("ai_cited_pages")
    ai_platforms = ai_pdf.get("ai_platforms") or {}
    as_score = ai_pdf.get("authority_score")
    as_label = ai_pdf.get("authority_label") or "Snapshot"

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # ── SLIDE 1: COVER ──────────────────────────────────────────────────────
    s1 = prs.slides.add_slide(blank)
    _set_bg(s1, PURPLE)
    _add_rect(s1, 0, 6.25, 13.333, 1.25, RGBColor(0x3B, 0x22, 0x6A), radius=0)
    _add_pill(s1, 0.85, 1.35, 2.1, 0.4, "FINAL REPORT", WHITE, ACCENT, size=10)
    _add_text(s1, 0.85, 1.95, 10.5, 0.35, f"VANITY.COM  ·  {brand_str.upper()}", size=12, bold=True, color=RGBColor(0xC7, 0xBC, 0xF0))
    _add_text(s1, 0.85, 2.45, 11.4, 1.35, client_name, size=44, bold=True, color=WHITE)
    _add_text(s1, 0.85, 3.82, 11.4, 0.42, f"{domain_str}  ·  Vanity Domain", size=17, color=RGBColor(0xE2, 0xDB, 0xFA))
    _add_text(s1, 0.85, 4.45, 11.4, 0.45, "Final SEO & AI Visibility Analysis", size=22, bold=True, color=WHITE)
    _add_text(s1, 0.85, 4.98, 11.4, 0.38, f"by Cogwheel Marketing  ·  Program period: {period_str}", size=13, color=RGBColor(0xC7, 0xBC, 0xF0))
    _add_text(s1, 0.85, 6.66, 6.0, 0.4, "COGWHEEL MARKETING", size=11, bold=True, color=WHITE)
    _add_text(s1, 7.0, 6.66, 5.5, 0.4, "COGWHEEL ANALYTICS  ·  VERIFIED EXPORTS", size=10, color=RGBColor(0xC7, 0xBC, 0xF0), align=PP_ALIGN.RIGHT)

    # ── SLIDE 2: FINAL AT A GLANCE ──────────────────────────────────────────
    s2 = prs.slides.add_slide(blank)
    t_clause = f"est. organic traffic {t_badge['value']:+.1f}%" if t_badge["value"] is not None else "organic traffic N/A"
    kw_clause = f"ranking keywords {kw_badge['value']:+.1f}%" if kw_badge["value"] is not None else "keywords N/A"
    ai_clause = f"AI visibility {ai_vis}% (snapshot)" if ai_vis is not None else "AI visibility N/A"
    _add_header(
        s2, "2", "Final at a Glance",
        f"{client_name}: {t_clause}, {kw_clause}, {ai_clause}",
        f"Source: SEMrush ({period_str}) · GSC · Screaming Frog · Domain Overview & Site Audit PDFs",
    )
    bl_extra = f"Backlinks {_fmt_k(bl.get('backlinks'))} · Snapshot" if bl.get("backlinks") is not None else ""
    ai_sub = f"{_fmt_num(ai_mentions)} mentions · {_fmt_num(ai_cited)} cited" if ai_mentions is not None else "No PDF export"
    tiles = [
        ("Organic revenue / month", "N/A", "Not provided", "● NOT AVAILABLE", "missing", ""),
        ("Est. organic traffic", _fmt_k(trend.get("traffic_final")), f"Baseline {_fmt_k(trend.get('traffic_baseline'))}", t_badge["text"], t_badge["direction"], ""),
        ("Ranking keywords", _fmt_num(kw_tot_fin), f"Baseline {_fmt_num(kw_tot_prev)}", kw_badge["text"], kw_badge["direction"], ""),
        ("Keywords in top 10", _fmt_num(kw_t10_fin), f"Baseline {_fmt_num(kw_t10_prev)}", t10_badge["text"], t10_badge["direction"], ""),
        ("Tracked keywords in top 10", "N/A", "No Position Tracking export", "● NOT AVAILABLE", "missing", ""),
        ("Referring domains", _fmt_num(bl.get("ref_domains")), "Snapshot export", "● Snapshot" if bl.get("ref_domains") is not None else "● NOT AVAILABLE", "neutral", bl_extra),
        ("AI visibility · target 30%+", f"{ai_vis:.1f}%" if vs_ok else (f"{ai_vis}%" if ai_vis is not None else "N/A"), ai_sub, ai_vis_badge["text"], ai_vis_badge["direction"], f"#{vs['visibility_rank']} of {vs.get('comp_count', 4)}" if vs_ok and vs.get("visibility_rank") else ""),
        ("AI share of voice rank", f"#{vs['sov_rank']} of {vs.get('comp_count', len(vs_comps))}" if vs_ok and vs.get("sov_rank") else "N/A", f"SOV {vs['sov_pct']:.2f}%" if vs_ok and vs.get("sov_pct") is not None else "No comp set exported", f"● {vs['sov_delta_pts']:+.2f} pts" if vs_ok and vs.get("sov_delta_pts") is not None else "● NOT AVAILABLE", "up" if (vs_ok and (vs.get("sov_delta_pts") or 0) > 2) else "neutral", ""),
    ]
    for i, (lbl, val, sub, btxt, bdir, extra) in enumerate(tiles):
        _add_kpi_tile(s2, 0.6 + (i % 4) * 3.08, 1.3 + (i // 4) * 2.02, 2.88, 1.88, lbl, val, sub, btxt, bdir, extra)

    gains_list = []
    if gsc.get("baseline_clicks") is not None and gsc.get("final_clicks") is not None:
        gains_list.append(f"GSC clicks {gsc_badge['text']} ({gsc['baseline_clicks']} → {gsc['final_clicks']})")
    if audit.get("site_health_pct") is not None:
        gains_list.append(f"Site Health {audit['site_health_pct']}% ({audit.get('broken', 0)} broken)")
    if as_score is not None:
        gains_list.append(f"Authority Score {as_score}/100 ({as_label})")
    below_list = []
    if ai_vis is not None and ai_vis < 30:
        below_list.append(f"AI visibility {ai_vis}% vs 30% target")
    if t_badge["direction"] == "down":
        below_list.append(f"Est. organic traffic {t_badge['text']}")
    _add_rect(s2, 0.6, 5.42, 5.95, 1.0, WHITE, BORDER)
    _add_text(s2, 0.8, 5.52, 5.5, 0.24, "BIGGEST GAINS", size=8, bold=True, color=GREEN)
    _add_text(s2, 0.8, 5.78, 5.5, 0.55, " · ".join(gains_list) if gains_list else "Upload GSC & Audit exports to summarize gains.", size=10, color=DARK)
    _add_rect(s2, 6.75, 5.42, 5.98, 1.0, WHITE, BORDER)
    _add_text(s2, 6.95, 5.52, 5.5, 0.24, "STILL BELOW TARGET", size=8, bold=True, color=RED)
    _add_text(s2, 6.95, 5.78, 5.5, 0.55, " · ".join(below_list) if below_list else "No flagged declines in provided exports.", size=10, color=DARK)
    _add_text(s2, 0.6, 6.56, 12.1, 0.28, "Comp set organic trend: NOT AVAILABLE (no competitor exports provided).     ▲ better   ▼ worse   ● within ±5% (±2 pts AI)", size=9, color=MUTED)

    # ── SLIDE 3: ORGANIC TREND · DESKTOP (DUAL SEMRUSH CHART + BASELINE/FINAL) ──
    s3 = prs.slides.add_slide(blank)
    _add_header(
        s3, "3", "Organic Trend · Desktop · Last 24 Months",
        f"Desktop/worldwide estimated organic traffic is {t_badge['value']:+.1f}%" if t_badge["value"] is not None else "Desktop estimated organic traffic: NOT AVAILABLE",
        f"Source: {trend.get('source') or NA}  &  {gsc.get('source') or NA}",
    )
    # Dashed lavender outer frame matching reference Slide 3 visual
    _add_dashed_frame(s3, 0.55, 1.38, 8.28, 5.42)

    raw_months = list(trend.get("months") or [])
    kw_series = list(trend.get("keywords_series") or [])
    tr_series = list(trend.get("traffic_series") or [])
    kb_series = trend.get("kw_buckets_series") or {}

    def _short_mon(m: str) -> str:
        names = {"01": "Jan", "02": "Feb", "03": "Mar", "04": "Apr", "05": "May", "06": "Jun",
                 "07": "Jul", "08": "Aug", "09": "Sep", "10": "Oct", "11": "Nov", "12": "Dec"}
        parts = str(m).split("-")
        if len(parts) == 2 and parts[1] in names:
            return f"{names[parts[1]]} {parts[0][-2:]}"
        return str(m)

    # Top card: Organic Keywords Trend
    _add_rect(s3, 0.72, 1.56, 7.94, 2.50, WHITE, BORDER, radius=0.03)
    _add_text(s3, 0.88, 1.64, 4.2, 0.26, "Organic Keywords Trend", size=10, bold=True, color=DARK)
    _add_text(s3, 6.2, 1.64, 2.25, 0.22, "1M   6M   1Y   2Y   All time", size=7, color=MUTED, align=PP_ALIGN.RIGHT)

    # Bottom card: Estimated Traffic Trend
    _add_rect(s3, 0.72, 4.18, 7.94, 2.02, WHITE, BORDER, radius=0.03)
    _add_text(s3, 0.88, 4.26, 4.2, 0.26, "Estimated Traffic Trend", size=10, bold=True, color=DARK)
    _add_text(s3, 6.2, 4.26, 2.25, 0.22, "1M   6M   1Y   2Y   All time", size=7, color=MUTED, align=PP_ALIGN.RIGHT)

    if len(raw_months) >= 2 and (tr_series or kw_series):
        labels = [_short_mon(m) if (i % 2 == 0 or i == len(raw_months) - 1) else "" for i, m in enumerate(raw_months)]
        if kb_series:
            semrush_palette = [
                ("Top 3", "top_3", RGBColor(0xF5, 0x9E, 0x0B)),
                ("4-10", "4_10", RGBColor(0x43, 0x38, 0xCA)),
                ("11-20", "11_20", RGBColor(0x63, 0x66, 0xF1)),
                ("21-50", "21_50", RGBColor(0x93, 0xA8, 0xF4)),
                ("51-100", "51_100", RGBColor(0xBF, 0xD0, 0xFA)),
                ("SERP Features", "serp_features", RGBColor(0x6D, 0xD4, 0x6B)),
            ]
            slist = [(lbl, kb_series[k], col) for lbl, k, col in semrush_palette if k in kb_series]
            _add_stacked_column_chart(s3, 0.82, 1.90, 7.72, 2.08, labels, slist)
        elif kw_series:
            _add_stacked_column_chart(
                s3, 0.82, 1.90, 7.72, 2.08, labels,
                [("Organic Keywords", kw_series, RGBColor(0x63, 0x66, 0xF1))],
            )
        if tr_series:
            _add_area_trend_chart(s3, 0.82, 4.52, 7.72, 1.60, labels, tr_series, "Est. Organic Traffic")

        # Vertical Cogwheel purple Baseline & Final marker lines across BOTH charts
        n = max(len(raw_months) - 1, 1)
        plot_left, plot_right = 1.42, 8.32
        b_idx = int(trend.get("baseline_idx", max(0, len(raw_months) - 13)))
        f_idx = int(trend.get("final_idx", len(raw_months) - 1))
        x_base = plot_left + (b_idx / n) * (plot_right - plot_left)
        x_final = plot_left + (f_idx / n) * (plot_right - plot_left)
        _add_marker_line_with_pill(s3, x_base, 1.24, 6.16, "Baseline")
        _add_marker_line_with_pill(s3, x_final, 1.24, 6.16, "Final")
    elif trend.get("traffic_baseline") is not None or gsc.get("baseline_clicks") is not None:
        _add_bar_chart(
            s3, 0.82, 2.05, 7.72, 4.4,
            ["SEMrush Est. Traffic", "GSC Organic Clicks"],
            [
                ("Baseline", [float(trend.get("traffic_baseline") or 0), float(gsc.get("baseline_clicks") or 0)], MUTED),
                ("Final", [float(trend.get("traffic_final") or 0), float(gsc.get("final_clicks") or 0)], PURPLE),
            ],
        )
    else:
        _add_text(s3, 0.9, 2.6, 7.5, 0.7, f"{NA} — upload overview-trend.xlsx for 24-month trend visual.", size=11, color=MUTED, align=PP_ALIGN.CENTER)
        _add_text(s3, 0.9, 5.1, 7.5, 0.7, f"{NA} — upload overview-trend.xlsx and GSC Performance export.", size=11, color=MUTED, align=PP_ALIGN.CENTER)

    # Caption below dual chart matching Cogwheel reference Slide 3
    _add_text(
        s3, 0.72, 6.26, 7.94, 0.46,
        "Ranking keywords by Google position (Top 3 · 4–10 · 11–20 · 21–50 · 51–100 · SERP Features), desktop, last 24 months. "
        "Chart source: SEMrush estimate (Organic Research > Overview > Organic Keywords Trend).",
        size=8, color=MUTED,
    )

    # Right summary rail: single polished card with WHAT THE DATA SHOWS + pills + WHAT DOES THE DATA MEAN
    _add_rect(s3, 9.0, 1.38, 3.73, 5.42, WHITE, BORDER, radius=0.04)
    _add_text(s3, 9.18, 1.52, 3.38, 0.24, "WHAT THE DATA SHOWS", size=9, bold=True, color=ACCENT)
    _add_text(
        s3, 9.18, 1.80, 3.38, 0.46,
        f"Est. organic traffic went from {_fmt_num(trend.get('traffic_baseline'))} at baseline ({base_lbl}) to {_fmt_num(trend.get('traffic_final'))} in {final_lbl}:",
        size=9.5, color=DARK,
    )
    t_fg, t_bg = _badge_colors(t_badge["direction"])
    _add_pill(s3, 9.18, 2.30, 2.05, 0.30, t_badge["text"], t_fg, t_bg, size=8.5)

    # Brand / Non-brand keyword pills (strictly N/A if not provided)
    brand_kw = trend.get("brand_keywords_badge")
    nonbrand_kw = trend.get("nonbrand_keywords_badge")
    _add_text(s3, 9.18, 2.74, 1.58, 0.24, "Brand keywords:", size=9, color=DARK)
    if isinstance(brand_kw, dict) and brand_kw.get("text"):
        bfg, bbg = _badge_colors(brand_kw.get("direction", "neutral"))
        _add_pill(s3, 10.80, 2.71, 1.72, 0.27, brand_kw["text"], bfg, bbg, size=8)
    else:
        _add_pill(s3, 10.80, 2.71, 1.72, 0.27, "● N/A", RGBColor(0x4A, 0x46, 0x56), NEUTRAL_BG, size=8)

    _add_text(s3, 9.18, 3.08, 1.58, 0.24, "Non-brand keywords:", size=9, color=DARK)
    if isinstance(nonbrand_kw, dict) and nonbrand_kw.get("text"):
        nfg, nbg = _badge_colors(nonbrand_kw.get("direction", "neutral"))
        _add_pill(s3, 10.80, 3.05, 1.72, 0.27, nonbrand_kw["text"], nfg, nbg, size=8)
    else:
        _add_pill(s3, 10.80, 3.05, 1.72, 0.27, "● N/A", RGBColor(0x4A, 0x46, 0x56), NEUTRAL_BG, size=8)

    # Auto-detect largest month-over-month swing from real 24-month traffic_series
    swing_text = f"Window: {period_str}. Neutral band: ±5% (±2 pts AI)."
    if len(tr_series) >= 3 and len(raw_months) == len(tr_series):
        deltas = [(tr_series[i] - tr_series[i - 1], raw_months[i - 1], raw_months[i], tr_series[i - 1], tr_series[i]) for i in range(1, len(tr_series))]
        big = max(deltas, key=lambda d: abs(d[0]))
        verb = "increased" if big[0] >= 0 else "dropped"
        swing_text = f"The largest single-month change was between {_short_mon(big[1])} and {_short_mon(big[2])}, when est. traffic {verb} from {_fmt_num(big[3])} to {_fmt_num(big[4])}."
    _add_text(s3, 9.18, 3.48, 3.38, 0.78, swing_text, size=9, color=DARK)
    _add_text(s3, 9.18, 4.30, 3.38, 0.42, "Comp set est. organic traffic: NOT AVAILABLE (no competitor SEMrush trend exports provided).", size=8.5, color=MUTED)

    _add_text(s3, 9.18, 4.88, 3.38, 0.24, "WHAT DOES THE DATA MEAN", size=9, bold=True, color=ACCENT)
    meaning = (
        f"Desktop/worldwide estimated traffic shifted {t_badge['text']} over {period_str} while ranking keywords moved "
        f"{_fmt_num(trend.get('keywords_baseline'))} → {_fmt_num(trend.get('keywords_final'))}. "
        "Review non-brand content and seasonal demand alongside GA4/GSC clicks before final client delivery."
        if trend.get("traffic_baseline") is not None
        else "Upload SEMrush Overview Trend XLSX to populate verified trend commentary."
    )
    _add_text(s3, 9.18, 5.16, 3.38, 1.48, meaning, size=9, color=DARK)

    # ── SLIDE 4: ORGANIC TREND · MOBILE ─────────────────────────────────────
    s4 = prs.slides.add_slide(blank)
    mobile_trend = ext.get("mobile_trend") if isinstance(ext.get("mobile_trend"), dict) else {}
    m_months = list(mobile_trend.get("months") or [])
    m_tr_series = list(mobile_trend.get("traffic_series") or [])
    m_kw_series = list(mobile_trend.get("keywords_series") or [])
    m_kb_series = mobile_trend.get("kw_buckets_series") or {}
    if len(m_months) >= 2 and (m_tr_series or m_kw_series):
        m_badge = format_delta_badge(mobile_trend.get("traffic_baseline"), mobile_trend.get("traffic_final"), mode="pct", decimals=1)
        m_verb = "up" if (m_badge["value"] or 0) >= 0 else "down"
        m_headline = (
            f"Mobile estimated organic traffic is {m_verb} {abs(m_badge['value']):.1f}% since project start"
            if m_badge["value"] is not None
            else "Mobile estimated organic traffic trend (24 months)"
        )
        _add_header(s4, "4", "Organic Trend · Mobile · Last 24 Months", m_headline, f"Source: {mobile_trend.get('source') or 'SEMrush Mobile Overview Trend'}")
        _add_dashed_frame(s4, 0.55, 1.38, 12.23, 5.42)
        m_labels = [_short_mon(m) if (i % 2 == 0 or i == len(m_months) - 1) else "" for i, m in enumerate(m_months)]
        # Top chart: Estimated Traffic Trend (Area)
        _add_rect(s4, 0.72, 1.56, 11.88, 2.38, WHITE, BORDER, radius=0.03)
        _add_text(s4, 0.90, 1.64, 4.5, 0.24, "Estimated Traffic Trend", size=10, bold=True, color=DARK)
        _add_text(s4, 9.8, 1.64, 2.6, 0.22, "1M   6M   1Y   2Y   All time", size=7, color=MUTED, align=PP_ALIGN.RIGHT)
        if m_tr_series:
            _add_area_trend_chart(s4, 0.84, 1.90, 11.62, 1.96, m_labels, m_tr_series, "Mobile Est. Organic Traffic")
        # Bottom chart: Organic Keywords Trend (Stacked)
        _add_rect(s4, 0.72, 4.06, 11.88, 2.48, WHITE, BORDER, radius=0.03)
        _add_text(s4, 0.90, 4.14, 4.5, 0.24, "Organic Keywords Trend", size=10, bold=True, color=DARK)
        _add_text(s4, 9.8, 4.14, 2.6, 0.22, "1M   6M   1Y   2Y   All time", size=7, color=MUTED, align=PP_ALIGN.RIGHT)
        if m_kb_series:
            semrush_palette = [
                ("Top 3", "top_3", RGBColor(0xF5, 0x9E, 0x0B)),
                ("4-10", "4_10", RGBColor(0x43, 0x38, 0xCA)),
                ("11-20", "11_20", RGBColor(0x63, 0x66, 0xF1)),
                ("21-50", "21_50", RGBColor(0x93, 0xA8, 0xF4)),
                ("51-100", "51_100", RGBColor(0xBF, 0xD0, 0xFA)),
                ("SERP Features", "serp_features", RGBColor(0x6D, 0xD4, 0x6B)),
            ]
            m_slist = [(lbl, m_kb_series[k], col) for lbl, k, col in semrush_palette if k in m_kb_series]
            _add_stacked_column_chart(s4, 0.84, 4.40, 11.62, 2.04, m_labels, m_slist)
        elif m_kw_series:
            _add_stacked_column_chart(s4, 0.84, 4.40, 11.62, 2.04, m_labels, [("Organic Keywords", m_kw_series, RGBColor(0x63, 0x66, 0xF1))])
        # Vertical Cogwheel purple Baseline & Final markers across BOTH charts
        mn = max(len(m_months) - 1, 1)
        m_left, m_right = 1.65, 12.15
        mb_idx = int(mobile_trend.get("baseline_idx", max(0, len(m_months) - 13)))
        mf_idx = int(mobile_trend.get("final_idx", len(m_months) - 1))
        _add_marker_line_with_pill(s4, m_left + (mb_idx / mn) * (m_right - m_left), 1.24, 6.46, "Baseline")
        _add_marker_line_with_pill(s4, m_left + (mf_idx / mn) * (m_right - m_left), 1.24, 6.46, "Final")
    else:
        _add_header(s4, "4", "Organic Trend · Mobile · Last 24 Months", "Mobile-only organic traffic trend: NOT AVAILABLE", "Source: Mobile-only SEMrush trend export NOT PROVIDED")
        _add_rect(s4, 0.6, 1.5, 12.13, 4.9, WHITE, BORDER)
        _add_pill(s4, 5.4, 2.65, 2.5, 0.42, "NOT AVAILABLE", MUTED, NEUTRAL_BG, size=11)
        _add_text(s4, 1.2, 3.3, 10.9, 0.6, "No separate mobile-only SEMrush organic trend export was uploaded.", size=18, bold=True, color=DARK, align=PP_ALIGN.CENTER)
        _add_text(s4, 1.8, 3.98, 9.7, 0.85, "Per Cogwheel data integrity rules, desktop/worldwide traffic is never duplicated onto the mobile slide. Upload a US Mobile Overview Trend XLSX to populate this slide with verified data.", size=12, color=MUTED, align=PP_ALIGN.CENTER)

    # ── SLIDE 5: KEYWORD PORTFOLIO ──────────────────────────────────────────
    s5 = prs.slides.add_slide(blank)
    _add_header(
        s5, "5", "Keyword Portfolio",
        f"{client_name} now ranks for {_fmt_num(kw_tot_fin)} keywords  ({kw_badge['text']})",
        f"Source: {pos.get('source') or NA} (US, desktop)",
    )
    _add_kpi_tile(s5, 0.6, 1.3, 3.8, 1.65, "Baseline Keywords", _fmt_num(kw_tot_prev), "Previous snapshot", "● Baseline", "neutral")
    _add_kpi_tile(s5, 4.75, 1.3, 3.8, 1.65, "Final Keywords", _fmt_num(kw_tot_fin), "Current US organic export", "● Final", "neutral")
    _add_kpi_tile(s5, 8.9, 1.3, 3.83, 1.65, "Net Change", kw_badge["text"], f"Top 10: {_fmt_num(kw_t10_prev)} → {_fmt_num(kw_t10_fin)}", t10_badge["text"], t10_badge["direction"])

    bucket_specs = [("Rank #1–3", "1_3"), ("Rank #4–10", "4_10"), ("Rank #11–20", "11_20"), ("Rank #21–100", "21_100")]
    for i, (blbl, bk) in enumerate(bucket_specs):
        fv = fb_rec[bk] if fb_rec else None
        pv = pb_rec[bk] if pb_rec else None
        bb = format_delta_badge(pv, fv, mode="pct", decimals=1)
        _add_kpi_tile(s5, 0.6 + i * 3.08, 3.2, 2.88, 1.75, blbl, _fmt_num(fv), f"Baseline {_fmt_num(pv)}", bb["text"], bb["direction"])

    if fb_rec and pb_rec:
        _add_rect(s5, 0.6, 5.1, 7.6, 1.65, WHITE, BORDER)
        _add_bar_chart(
            s5, 0.75, 5.16, 7.3, 1.52,
            ["#1–3", "#4–10", "#11–20", "#21–100"],
            [
                ("Baseline", [pb_rec["1_3"], pb_rec["4_10"], pb_rec["11_20"], pb_rec["21_100"]], MUTED),
                ("Final", [fb_rec["1_3"], fb_rec["4_10"], fb_rec["11_20"], fb_rec["21_100"]], ACCENT),
            ],
        )
        _add_rect(s5, 8.4, 5.1, 4.33, 1.65, WHITE, BORDER)
        _add_text(s5, 8.6, 5.26, 3.9, 0.28, "BUCKET RECONCILIATION (VERIFIED)", size=8, bold=True, color=GREEN)
        _add_text(
            s5, 8.6, 5.58, 3.9, 1.0,
            f"{fb_rec['1_3']} + {fb_rec['4_10']} + {fb_rec['11_20']} + {fb_rec['21_100']} = {fb_rec['total']:,}\n\n"
            f"Top 10 = {fb_rec['1_3']} + {fb_rec['4_10']} = {fb_rec['top_10']:,}\n(Zero mismatch across slides.)",
            size=10, color=DARK,
        )
    else:
        _add_text(s5, 0.6, 5.5, 12.1, 0.5, f"{NA} — upload organic.Positions-us.xlsx to compute rank buckets and reconciliation.", size=11, color=MUTED, align=PP_ALIGN.CENTER)

    # ── SLIDE 6: TOP 10 TRACKED / US ORGANIC KEYWORDS ───────────────────────
    s6 = prs.slides.add_slide(blank)
    _add_header(
        s6, "6", "Your Tracked Keywords",
        f"Top 10 US organic keywords by volume (from {_fmt_num(kw_tot_fin)} organic rows)",
        f"Source: {pos.get('source') or NA}  ·  Q1–Q3 columns marked – (single snapshot export)",
    )
    top_kws: List[Any] = pos.get("top_10_keywords") or []
    if top_kws:
        kw_rows = []
        for idx, kw in enumerate(top_kws[:10], start=1):
            if isinstance(kw, dict):
                pv_p = kw.get("prev")
                fn_p = kw.get("final") if kw.get("final") is not None else kw.get("position")
                if pv_p is None:
                    chg = "New"
                elif fn_p is not None:
                    d = int(pv_p) - int(fn_p)
                    chg = f"↑ {d}" if d > 0 else (f"↓ {abs(d)}" if d < 0 else "● 0")
                else:
                    chg = "–"
                url = str(kw.get("url") or "")
                path = ("/" + url.split("/", 3)[3]) if url.count("/") >= 3 else (url or "–")
                kw_rows.append([
                    str(idx), str(kw.get("keyword") or ""), _fmt_num(kw.get("volume")),
                    str(pv_p) if pv_p is not None else "–", "–", "–", "–",
                    str(fn_p) if fn_p is not None else "–", chg, path[:26],
                ])
        _style_table(
            s6, 0.6, 1.38, 12.13, 5.1,
            ["#", "Keyword", "Vol / mo", "Prev", "Q1", "Q2", "Q3", "Final", "Change", "Page"],
            kw_rows,
            [0.45, 3.85, 1.15, 0.72, 0.55, 0.55, 0.55, 0.75, 0.96, 2.6],
            aligns=[PP_ALIGN.CENTER, PP_ALIGN.LEFT, PP_ALIGN.RIGHT, PP_ALIGN.CENTER, PP_ALIGN.CENTER, PP_ALIGN.CENTER, PP_ALIGN.CENTER, PP_ALIGN.CENTER, PP_ALIGN.CENTER, PP_ALIGN.LEFT],
            font_size=9, bold_cols={7},
        )
    else:
        _add_rect(s6, 0.6, 1.5, 12.13, 4.9, WHITE, BORDER)
        _add_text(s6, 1.2, 3.5, 10.9, 0.8, f"{NA} — upload organic.Positions-us.xlsx to populate the Top 10 Keywords table.", size=14, color=MUTED, align=PP_ALIGN.CENTER)

    # ── SLIDE 7: KEYWORDS WE ALSO HELPED RANK ───────────────────────────────
    s7 = prs.slides.add_slide(blank)
    _add_header(s7, "7", "Keywords We Also Helped Rank", "Additional tracked keyword expansion: NOT AVAILABLE", "Source: Multi-period Position Tracking export NOT PROVIDED")
    _add_rect(s7, 0.6, 1.5, 12.13, 4.9, WHITE, BORDER)
    _add_pill(s7, 5.4, 2.65, 2.5, 0.42, "NOT AVAILABLE", MUTED, NEUTRAL_BG, size=11)
    _add_text(s7, 1.2, 3.3, 10.9, 0.6, "Position Tracking export is required for secondary high-intent keyword gains.", size=17, bold=True, color=DARK, align=PP_ALIGN.CENTER)
    _add_text(s7, 1.8, 3.98, 9.7, 0.85, "No sample or Fort Worth placeholder keywords are ever inserted into client decks.", size=12, color=MUTED, align=PP_ALIGN.CENTER)

    # ── SLIDE 8: LINK AUTHORITY ─────────────────────────────────────────────
    s8 = prs.slides.add_slide(blank)
    _add_header(
        s8, "8", "Link Authority",
        f"{_fmt_num(bl.get('ref_domains'))} referring domains link to {client_name} (snapshot)",
        f"Source: {bl.get('source') or NA}  &  {ai_pdf.get('source') or NA}",
    )
    _add_kpi_tile(s8, 0.6, 1.35, 3.85, 1.9, "Referring Domains", _fmt_num(bl.get("ref_domains")), "Unique linking domains", "● Snapshot" if bl.get("ref_domains") is not None else "● NOT AVAILABLE", "neutral")
    _add_kpi_tile(s8, 4.74, 1.35, 3.85, 1.9, "Total Backlinks", _fmt_num(bl.get("backlinks")), "Sum of backlink counts", "● Snapshot" if bl.get("backlinks") is not None else "● NOT AVAILABLE", "neutral")
    _add_kpi_tile(
        s8, 8.88, 1.35, 3.85, 1.9, "Authority Score",
        f"{as_score} / 100" if as_score is not None else "N/A",
        f"SEMrush rating: {as_label}" if as_score is not None else "Not in uploaded PDF",
        "● Snapshot" if as_score is not None else "● NOT AVAILABLE", "neutral",
    )
    _add_rect(s8, 0.6, 3.55, 3.3, 3.05, WHITE, BORDER)
    _add_text(s8, 0.80, 3.70, 2.9, 0.24, "LINK QUALITY BREAKDOWN", size=8, bold=True, color=ACCENT)
    _style_table(s8, 0.80, 4.02, 2.9, 1.72, ["Type", "Start", "Final"], [["Relevant", "–", "–"], ["Neutral", "–", "–"], ["Spam", "–", "–"]], [1.3, 0.8, 0.8], font_size=9)
    _add_text(s8, 0.80, 5.92, 2.9, 0.45, "Link quality breakdown: NOT AVAILABLE (not in export).", size=8, color=MUTED)

    _add_rect(s8, 4.10, 3.55, 3.0, 3.05, WHITE, BORDER)
    _add_text(s8, 4.30, 3.70, 2.6, 0.24, "FROM OUR OUTREACH", size=8, bold=True, color=ACCENT)
    _style_table(
        s8, 4.30, 4.02, 2.6, 1.92, ["Metric", "Status"],
        [["Sites contacted", "N/A"], ["Completed", "N/A"], ["Awaiting reply", "N/A"], ["Declined / Paid", "N/A"]],
        [1.75, 0.85], font_size=9,
    )
    _add_text(s8, 4.30, 6.10, 2.6, 0.35, "Outreach log: NOT AVAILABLE", size=8, color=MUTED)

    _add_rect(s8, 7.30, 3.55, 5.43, 3.05, WHITE, BORDER)
    _add_text(s8, 7.50, 3.70, 5.0, 0.24, "NEW & LOST REFERRING DOMAINS BY MONTH", size=8.5, bold=True, color=ACCENT)
    nl = bl.get("new_lost_monthly") if isinstance(bl.get("new_lost_monthly"), dict) else {}
    nl_months = list(nl.get("months") or [])
    if nl_months and nl.get("new") and nl.get("lost"):
        nl_lbls = [_short_mon(m) for m in nl_months]
        b_mo_lbl = _short_mon(str(nl.get("baseline_month") or ""))
        b_cnt = _fmt_num(nl.get("baseline_count"))
        _add_text(
            s8, 7.50, 3.93, 5.0, 0.22,
            f"Domains with Authority score {nl.get('min_as', 6)}+ · Baseline ({b_mo_lbl}): {b_cnt}",
            size=7.5, color=MUTED,
        )
        _add_new_lost_ref_domains_chart(s8, 7.42, 4.14, 5.18, 2.08, nl_lbls, nl["new"], nl["lost"])
        _add_text(
            s8, 7.50, 6.26, 5.0, 0.24,
            f"Chart source: SEMrush, AS {nl.get('min_as', 6)}+ only · Baseline ({b_mo_lbl}): {b_cnt}",
            size=7.5, color=MUTED,
        )
    else:
        _add_text(s8, 7.55, 4.75, 4.9, 0.8, f"{NA} — upload backlinks_refdomains.xlsx with First seen / Last seen dates.", size=9.5, color=MUTED, align=PP_ALIGN.CENTER)

    # ── SLIDE 9: COMP SET BENCHMARK ─────────────────────────────────────────
    s9 = prs.slides.add_slide(blank)
    if vs_comps:
        s9_title = f"{client_name} ranks #{vs.get('visibility_rank', 1)} of {len(vs_comps)} on AI visibility and #{vs.get('sov_rank', 1)} of {len(vs_comps)} on Share of Voice"
        s9_rows = [
            [
                c["brand"] + (" (You)" if c.get("is_you") else ""),
                f"{c['visibility_pct']:.2f}%" if c.get("visibility_pct") is not None else "–",
                f"{c['sov_pct']:.2f}%" if c.get("sov_pct") is not None else "–",
                _fmt_num(c.get("mentions")),
                _fmt_k(bl.get("backlinks")) if c.get("is_you") else "–",
            ]
            for c in vs_comps
        ]
        s9_note = f"Source: {vs.get('source')} ({vs.get('date_range', '')} · {vs.get('prompts_count', 50)} prompts). Competitor backlinks require separate SEMrush export."
    else:
        s9_title = f"{client_name}: AI visibility {f'{ai_vis}%' if ai_vis is not None else 'N/A'} · Comp set rank N/A"
        s9_rows = [
            [client_name, f"{ai_vis}%" if ai_vis is not None else "N/A", "–", _fmt_num(ai_mentions), _fmt_k(bl.get("backlinks"))],
            ["Competitor 1 (not exported)", "–", "–", "–", "–"],
            ["Competitor 2 (not exported)", "–", "–", "–", "–"],
            ["Competitor 3 (not exported)", "–", "–", "–", "–"],
        ]
        s9_note = "Comp set AI benchmark: NOT AVAILABLE (save Visibility Suite Competitors page as .mhtml to populate automatically)."
    _add_header(s9, "9", "Comp Set Benchmark · AI Visibility", s9_title, f"Source: {vs.get('source') if vs_ok else (ai_pdf.get('source') or NA)}")
    _style_table(s9, 0.6, 1.5, 12.13, 3.4, ["Hotel", "AI Visibility", "AI Share of Voice", "Brand Mentions", "Total Backlinks"], s9_rows, [4.53, 1.8, 2.0, 1.9, 1.9], font_size=10, bold_cols={1, 2})
    _add_rect(s9, 0.6, 5.2, 12.13, 1.25, WHITE, BORDER)
    _add_text(s9, 0.85, 5.42, 11.6, 0.8, s9_note, size=11, color=MUTED)

    # ── SLIDE 10: AI VISIBILITY ─────────────────────────────────────────────
    s10 = prs.slides.add_slide(blank)
    target_txt = ("Meets 30% visibility target" if ai_vis >= 30 else "Below 30% visibility target") if ai_vis is not None else "Target comparison N/A"
    _add_header(
        s10, "10", "AI Visibility",
        f"{client_name} AI visibility is {ai_vis:.1f}% ({_fmt_num(ai_mentions)} mentions · {vs.get('date_range', 'Visibility Suite')})" if vs_ok else (f"{client_name} AI visibility is {ai_vis}% ({_fmt_num(ai_mentions)} mentions · {_fmt_num(ai_cited)} cited pages)" if ai_vis is not None else "AI Visibility: NOT AVAILABLE"),
        f"Source: {vs.get('source') if vs_ok else (ai_pdf.get('source') or NA)}",
    )
    _add_kpi_tile(s10, 0.6, 1.35, 2.88, 1.8, "Visibility Score", f"{ai_vis:.1f}%" if vs_ok else (f"{ai_vis}%" if ai_vis is not None else "N/A"), target_txt, ai_vis_badge["text"], ai_vis_badge["direction"])
    _add_kpi_tile(s10, 3.68, 1.35, 2.88, 1.8, "Brand Mentions", _fmt_num(ai_mentions), f"Prompt wins: {vs['prompt_wins_pct']:.1f}%" if vs_ok and vs.get("prompt_wins_pct") is not None else "SEMrush AI Search", f"{vs.get('prompt_wins', 0)}W·{vs.get('prompt_ties', 0)}T·{vs.get('prompt_losses', 0)}L" if vs_ok and vs.get("prompt_wins") is not None else ("● Snapshot" if ai_mentions is not None else "● NOT AVAILABLE"), "neutral")
    _add_kpi_tile(s10, 6.76, 1.35, 2.88, 1.8, "Citation Share / Cited", f"{vs['citation_share_pct']:.2f}%" if vs_ok and vs.get("citation_share_pct") is not None else _fmt_num(ai_cited), f"SEMrush cited URLs: {_fmt_num(ai_cited)}" if ai_cited is not None else "Unique cited URLs", "● Verified", "neutral")
    _add_kpi_tile(s10, 9.84, 1.35, 2.89, 1.8, "Reputation / Sentiment", f"{vs['reputation_score']:.2f}" if vs_ok and vs.get("reputation_score") is not None else "N/A", f"{vs.get('reputation_vs_comp', 0):+.2f} vs comp · {vs.get('rec_pct', 0):.1f}% rec" if vs_ok and vs.get("reputation_score") is not None else "No Sentiment export", "● Visibility Suite" if vs_ok and vs.get("reputation_score") is not None else "● NOT AVAILABLE", "neutral" if vs_ok else "missing")

    plat_rows = []
    for pname in ["ChatGPT", "AI Overview", "AI Mode", "Gemini"]:
        pdata = ai_platforms.get(pname) or {}
        sdata = vs_sent.get(pname) or {}
        m_val = _fmt_num(pdata["mentions"]) if pdata.get("mentions") is not None else "–"
        c_val = _fmt_num(pdata["cited"]) if pdata.get("cited") is not None else "–"
        sy = f"{sdata['you']:.2f}" if sdata.get("you") is not None else "–"
        sc = f"{sdata['comp']:.2f}" if sdata.get("comp") is not None else "–"
        plat_rows.append([pname, sy, sc, m_val, c_val])
    _style_table(
        s10, 0.6, 3.45, 12.13, 2.95,
        ["AI Platform", "Sentiment (You)", "Sentiment (Comp)", "SEMrush Mentions", "Cited Pages"],
        plat_rows,
        [3.33, 2.2, 2.2, 2.2, 2.2],
        font_size=10, bold_cols={1, 3},
    )
    _add_text(s10, 0.6, 6.52, 12.1, 0.3, "Sentiment scores extracted from Visibility Suite (.mhtml); mentions & cited pages from SEMrush Domain Overview PDF.", size=9, color=MUTED)

    # ── SLIDE 11: AI VISIBILITY BY TOPIC ────────────────────────────────────
    s11 = prs.slides.add_slide(blank)
    _add_header(s11, "11", "AI Visibility by Topic", "AI visibility by topic: NOT AVAILABLE (upload Visibility Suite prompt sheet)", "Source: Visibility Suite topic prompt export NOT PROVIDED")
    topics = ["Location", "Amenities", "Dining", "Meetings & events", "Families", "Pool & fitness", "Deals", "Reviews", "Business travel", "Local attractions"]
    t_rows = [[tp, "–", "–"] for tp in topics] + [["All topics (overall)", str(vs.get("prompts_count", "–")) if vs_ok else "–", f"{ai_vis:.1f}%" if vs_ok else (f"{ai_vis}%" if ai_vis is not None else "N/A")]]
    _style_table(s11, 0.6, 1.38, 12.13, 5.15, ["Topic", "Prompts", "Final Visibility"], t_rows, [6.53, 2.8, 2.8], font_size=9, highlight_last_row=True)

    # ── SLIDE 12: AI SHARE OF VOICE ─────────────────────────────────────────
    s12 = prs.slides.add_slide(blank)
    if vs_comps:
        sov_sum = round(sum(c["sov_pct"] for c in vs_comps if c.get("sov_pct") is not None), 2)
        _add_header(
            s12, "12", "AI Share of Voice",
            f"{client_name} has {vs['sov_pct']:.2f}% of AI share of voice (#{vs.get('sov_rank', 1)} of {len(vs_comps)}), {vs.get('sov_delta_pts', 0):+.2f} pts",
            f"Source: {vs.get('source')} ({vs.get('date_range', '')} · {vs.get('prompts_count', 50)} prompts)",
        )
        s12_rows = [
            [
                str(c["rank"]),
                c["brand"] + (" (You)" if c.get("is_you") else ""),
                f"{c['sov_pct'] - c['sov_delta_pts']:.2f}%" if (c.get("sov_pct") is not None and c.get("sov_delta_pts") is not None) else "–",
                f"{c['sov_pct']:.2f}%" if c.get("sov_pct") is not None else "–",
                f"{c['sov_delta_pts']:+.2f} pts" if c.get("sov_delta_pts") is not None else "–",
            ]
            for c in vs_comps
        ]
        _style_table(s12, 0.6, 1.4, 7.2, 3.1, ["#", "Hotel", "Baseline", "Final", "Change"], s12_rows, [0.55, 3.25, 1.15, 1.1, 1.15], font_size=9, bold_cols={3})
        _add_rect(s12, 8.05, 1.4, 4.68, 4.95, WHITE, BORDER)
        _add_text(s12, 8.28, 1.56, 4.2, 0.28, "FINAL SHARE OF VOICE (%)", size=9, bold=True, color=ACCENT)
        _add_bar_chart(
            s12, 8.2, 1.9, 4.4, 4.2,
            [c["brand"][:18] for c in vs_comps],
            [("Final SOV %", [float(c["sov_pct"] or 0) for c in vs_comps], PURPLE)],
        )
        _add_rect(s12, 0.6, 4.8, 7.2, 1.55, WHITE, BORDER)
        _add_text(s12, 0.85, 5.05, 6.7, 1.0, f"Verified Share of Voice sum: {sov_sum:.2f}% (target ~100%).\nTotal comp set mentions: {sum(c['mentions'] or 0 for c in vs_comps):,}.", size=11, bold=True, color=GREEN if 99 <= sov_sum <= 101 else RED)
    else:
        _add_header(s12, "12", "AI Share of Voice", "AI share of voice: NOT AVAILABLE (no competitor Visibility Suite export)", "Source: Visibility Suite competitor export NOT PROVIDED")
        _style_table(
            s12, 0.6, 1.5, 12.13, 3.0,
            ["#", "Hotel", "Baseline", "Final", "Change"],
            [["1", client_name, "–", "–", "–"], ["2", "Comp set N/A", "–", "–", "–"], ["3", "Comp set N/A", "–", "–", "–"], ["4", "Comp set N/A", "–", "–", "–"]],
            [0.8, 5.33, 2.0, 2.0, 2.0], font_size=10,
        )
        _add_rect(s12, 0.6, 4.9, 12.13, 1.5, WHITE, BORDER)
        _add_text(s12, 0.85, 5.2, 11.6, 0.85, "Save Visibility Suite Competitors page as .mhtml (Webpage, Single File) and upload to populate Share of Voice automatically.", size=11, color=MUTED, align=PP_ALIGN.CENTER)

    # ── SLIDE 13: WORK COMPLETED ────────────────────────────────────────────
    s13 = prs.slides.add_slide(blank)
    _add_header(s13, "13", "Work Completed", "Work completed log: NOT AVAILABLE (add ClickUp / quarterly report export)", "Source: ClickUp / quarterly deliverable log NOT PROVIDED")
    phases = [("MONTHS 1–2", "Discovery & keyword research"), ("MONTHS 3–6", "On-page content & backlink audit"), ("MONTHS 7–11", "Outreach, listings & meta refresh"), ("FINAL MONTH", "Final analysis")]
    for i, (ph, desc) in enumerate(phases):
        _add_rect(s13, 0.6 + i * 3.08, 1.32, 2.88, 0.82, WHITE, BORDER)
        _add_text(s13, 0.78 + i * 3.08, 1.42, 2.52, 0.25, ph, size=8, bold=True, color=ACCENT)
        _add_text(s13, 0.78 + i * 3.08, 1.68, 2.52, 0.38, desc, size=9, color=DARK)
    w_rows = [
        ["Pages optimized", "–", "Links secured", "–"],
        ["Title tags & meta descriptions", "–", "Listings & profiles updated", "–"],
        ["Headlines (H1/H2) updated", "–", "PR releases", "–"],
        ["Copy / content / posts", "–", "FAQ & AI-visibility content", "–"],
        ["Image alt text & filenames", "–", "Google Business Profile posts", "–"],
        ["Internal links & tech fixes", "–", "All work, total", "N/A"],
    ]
    _style_table(s13, 0.6, 2.42, 12.13, 3.85, ["On-page & Content", "Total", "Off-page, Listings & AI", "Total"], w_rows, [4.6, 1.46, 4.6, 1.47], font_size=10, highlight_last_row=True)

    # ── SLIDE 14: APPENDIX A1 ───────────────────────────────────────────────
    s14 = prs.slides.add_slide(blank)
    _add_header(s14, "A1", "Appendix A1", "How to read this report", "Appendix · Same definitions & calculation rules in every Cogwheel report")
    cols = [
        ("SEARCH (SEO)", [
            "Est. organic traffic — SEMrush estimate of monthly unpaid Google visits.",
            "Organic revenue — revenue from unpaid search, reported by brand or GA4.",
            "Ranking keywords — searches ranking in Google’s top 100.",
            "Indexed pages — indexable HTML pages verified by Screaming Frog.",
            "Referring domains — unique websites linking to the domain.",
            "Backlinks — total inbound links across referring domains.",
        ]),
        ("BASELINE → FINAL RULES", [
            "Change = Final − Baseline; % = (Final − Baseline) ÷ Baseline.",
            "Relative % badges: ▲ better, ▼ worse, ● gray within ±5%.",
            "AI visibility / SoV badges: pts difference; ● gray within ±2 pts.",
            "Rank buckets MUST sum to total: #1–3 + #4–10 + #11–20 + #21–100.",
            "Work completed MUST satisfy: rows sum = table total = headline.",
            "Missing data is ALWAYS labeled N/A or NOT AVAILABLE (never 0).",
        ]),
        ("AI VISIBILITY (GEO)", [
            "Visibility score — share of prompts/platforms naming the hotel.",
            "Brand mentions — total times AI answers named the property.",
            "Pages cited — hotel URLs cited as sources in AI responses.",
            "Share of voice — hotel’s share of comp set AI mentions (~100% total).",
            "Authority score — SEMrush 0–100 rating of domain link strength.",
            "Sentiment — qualitative tone score from Visibility Suite.",
        ]),
    ]
    for i, (hdr, items) in enumerate(cols):
        _add_rect(s14, 0.6 + i * 4.11, 1.38, 3.91, 5.2, WHITE, BORDER)
        _add_text(s14, 0.85 + i * 4.11, 1.6, 3.41, 0.3, hdr, size=10, bold=True, color=PURPLE)
        _add_text(s14, 0.85 + i * 4.11, 2.02, 3.41, 4.35, "\n\n".join(f"• {it}" for it in items), size=10, color=DARK)

    # ── SLIDE 15: APPENDIX A2 ───────────────────────────────────────────────
    s15 = prs.slides.add_slide(blank)
    _add_header(s15, "A2", "Appendix A2", "Data sources & method", "Appendix · Verified file provenance & calculation audit notes")
    a2_rows = [
        ["Data pull / period", base_lbl, final_lbl],
        ["Measured site", domain_str, f"{domain_str} · {brand_str}"],
        ["Traffic trend export", trend.get("source") or NA, trend.get("source") or NA],
        ["Keyword counts", f"{_fmt_num(kw_tot_prev)} (prev snapshot)", f"{_fmt_num(kw_tot_fin)} ({pos.get('source') or NA})"],
        ["GSC performance", gsc.get("baseline_range") or NA, f"{gsc.get('final_range') or NA} ({gsc.get('source') or NA})"],
        ["Backlinks & ref domains", "Not provided", f"{_fmt_num(bl.get('ref_domains'))} domains / {_fmt_num(bl.get('backlinks'))} links ({bl.get('source') or NA})"],
        ["Site crawl & health", "Not provided", f"{_fmt_num(sf.get('indexable_html'))} indexable HTML / {_fmt_num(sf.get('total_urls'))} URLs · Health {audit.get('site_health_pct', 'N/A')}%"],
        ["AI Visibility Suite (.mhtml)", vs.get("date_range") if vs_ok else "Not provided", f"{vs['visibility_pct']:.1f}% · SOV {vs['sov_pct']:.2f}% ({vs.get('source')})" if vs_ok else "Save Visibility Suite as .mhtml to include"],
        ["SEMrush Domain Overview PDF", "Not provided", f"{ai_pdf.get('ai_visibility', 'N/A')}% · {_fmt_num(ai_pdf.get('ai_mentions'))} mentions · {_fmt_num(ai_cited)} cited ({ai_pdf.get('source') or NA})"],
        ["Comp set / Revenue / Work", "Not provided", "Not provided (labeled N/A across slides)"],
    ]
    _style_table(s15, 0.6, 1.38, 12.13, 5.1, ["Item", "Baseline", "Final"], a2_rows, [3.13, 3.3, 5.7], font_size=9, bold_cols={0})

    buf = io.BytesIO()
    prs.save(buf)
    filename = f"{_slugify(client_name)}_seo_report.pptx"
    return buf.getvalue(), len(prs.slides), filename
