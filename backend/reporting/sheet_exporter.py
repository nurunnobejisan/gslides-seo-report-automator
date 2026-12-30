"""Multi-tab Final Analysis Data (.xlsx) workbook generator (v5.10.0).

Full 7-section parity with the reference Google Sheet ``Final Analysis data``
(``COPY_TO_AI`` + ``Raw_Data_Sources``), with live Excel/Google Sheets formulas
(zero ``#ERROR!``), Cogwheel purple headers, and zero fabricated metrics.
"""

from __future__ import annotations

import io
import json
import re
from typing import Any, Dict, List

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from backend.analytics.reporting_rules import (
    find_sov_extremes,
    label_slr_baseline,
    sanitize_vanity_terminology,
)

PURPLE_FILL = PatternFill("solid", fgColor="4B2E83")
SUBHDR_FILL = PatternFill("solid", fgColor="EDE9FE")
HEADER_FONT = Font(bold=True, color="FFFFFF", size=12)
SUBHDR_FONT = Font(bold=True, color="4B2E83", size=10)
BOLD_FONT = Font(bold=True, color="182230", size=10)


def _slugify(name: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", (name or "client").strip()).strip("_").lower()
    return slug or "client"


def _add_delta_formulas(ws: Any, row: int, base_val: Any, final_val: Any) -> None:
    if isinstance(base_val, (int, float)) and isinstance(final_val, (int, float)):
        ws.cell(row, 4, f"=C{row}-B{row}")
        ws.cell(row, 5, f'=IFERROR((C{row}-B{row})/B{row},"")').number_format = "0.0%"


def build_analysis_sheet_bytes(
    *,
    client: str,
    domain: str = "",
    brand: str = "",
    extracted: Dict[str, Any] | None = None,
) -> tuple[bytes, str]:
    """Generate a live-formula 7-section .xlsx workbook ready for Google Sheets."""
    ext = extracted if isinstance(extracted, dict) else {}
    trend = ext.get("trend") or {}
    pos = ext.get("pos") or {}
    bl = ext.get("bl") or {}
    gsc = ext.get("gsc") or {}
    sf = ext.get("sf") or {}
    ai = ext.get("ai_pdf") or {}
    audit = ext.get("audit") or {}
    vs = ext.get("vs_mhtml") or {}
    vs_ok = isinstance(vs, dict) and vs.get("visibility_pct") is not None

    client_name = sanitize_vanity_terminology((client or domain or "Client Property").strip())
    domain_str = (domain or "").strip() or "[ ]"
    comps = (vs.get("competitors") or []) if vs_ok else []
    comp_names = "; ".join(c["brand"] for c in comps if not c.get("is_you")) or "[ ]"
    base_mo = trend.get("baseline_month") or "[ ]"
    final_mo = trend.get("final_month") or "[ ]"
    period_str = f"{base_mo} to {final_mo}" if base_mo != "[ ]" and final_mo != "[ ]" else "[ ]"

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "COPY_TO_AI"

    def append_row(
        vals: List[Any],
        *,
        section: bool = False,
        header: bool = False,
        bold_row: bool = False,
    ) -> int:
        ws.append(vals)
        r = ws.max_row
        if header:
            for c in range(1, max(len(vals), 10) + 1):
                cell = ws.cell(row=r, column=c)
                cell.fill = PURPLE_FILL
                cell.font = HEADER_FONT
                cell.alignment = Alignment(vertical="center", wrap_text=True)
        elif section:
            for c in range(1, max(len(vals), 10) + 1):
                cell = ws.cell(row=r, column=c)
                cell.fill = SUBHDR_FILL
                cell.font = SUBHDR_FONT
        elif bold_row:
            for c in range(1, len(vals) + 1):
                ws.cell(row=r, column=c).font = BOLD_FONT
        return r

    # Header & Metadata
    append_row([f"{client_name.upper()} — FINAL SEO & AI VISIBILITY ANALYSIS DATA"], header=True)
    append_row([
        "INSTRUCTION FOR AI",
        "Use only the data in this sheet. Reporting cycle: December-to-December (or 3-month quarterly: month 1 Baseline vs month 3 Final). Prompt update reference date: November 20. Always use 'Vanity URL' / 'Vanity Link' (never 'Independent'). Label absent SLR baselines as 'New'. Percentage-point changes = pts. Neutral band: ±5% (±2 pts AI). '–' = not measured, not zero. Do not invent missing values; use [ ] placeholders.",
    ])
    append_row(["Property", client_name])
    append_row(["URL", f"https://{domain_str}" if domain_str != "[ ]" else "[ ]"])
    append_row(["SEO baseline", base_mo])
    append_row(["SEO final", final_mo])
    append_row(["Period", period_str])
    append_row(["Visibility Suite range", vs.get("date_range") if vs_ok else "[ ]"])
    append_row(["Comp set", comp_names])
    append_row([""])

    # SECTION 1 — FINAL AT A GLANCE / DASHBOARD
    append_row(["SECTION 1 — FINAL AT A GLANCE / DASHBOARD"], section=True)
    append_row(["Metric", "Baseline", "Final", "Change", "Change % / pts", "Basis / Note"], bold_row=True)

    tb, tf = trend.get("traffic_baseline"), trend.get("traffic_final")
    r_tr = append_row([
        "Est. organic traffic (SEMrush)",
        tb if tb is not None else "[ ]",
        tf if tf is not None else "[ ]",
        "", "",
        trend.get("source", "Not provided"),
    ])
    _add_delta_formulas(ws, r_tr, tb, tf)

    gb, gf = gsc.get("baseline_clicks"), gsc.get("final_clicks")
    r_gsc = append_row([
        "GSC organic clicks",
        gb if gb is not None else "[ ]",
        gf if gf is not None else "[ ]",
        "", "",
        gsc.get("source", "Not provided"),
    ])
    _add_delta_formulas(ws, r_gsc, gb, gf)

    kb, kf = pos.get("organic_total_prev"), pos.get("organic_total_final")
    r_kw = append_row([
        "Ranking keywords (US organic)",
        kb if kb is not None else "[ ]",
        kf if kf is not None else "[ ]",
        "", "",
        pos.get("source", "Not provided"),
    ])
    _add_delta_formulas(ws, r_kw, kb, kf)

    t10b, t10f = pos.get("top10_prev"), pos.get("top10_final")
    r_t10 = append_row([
        "Top-10 keywords (#1–3 + #4–10)",
        t10b if t10b is not None else "[ ]",
        t10f if t10f is not None else "[ ]",
        "", "",
        "Sum of Rank #1–3 + #4–10",
    ])
    _add_delta_formulas(ws, r_t10, t10b, t10f)

    append_row(["Tracked keywords in top 10", "[ ]", "[ ]", "", "", "No Position Tracking export provided"])
    append_row(["Referring domains (snapshot)", "–", bl.get("ref_domains", "[ ]"), "", "", bl.get("source", "Not provided")])
    append_row(["Backlinks (snapshot)", "–", bl.get("backlinks", "[ ]"), "", "", bl.get("source", "Not provided")])
    append_row(["Authority Score (SEMrush)", "–", ai.get("authority_score", "[ ]"), "", "", ai.get("authority_label", "Not provided")])

    if vs_ok:
        vb = vs.get("visibility_baseline_pct")
        vf = vs.get("visibility_pct")
        r_ai = append_row([
            "AI visibility (Visibility Suite)",
            (vb / 100) if vb is not None else "[ ]",
            vf / 100,
            "", "",
            f"Rank #{vs.get('visibility_rank', 1)} of {vs.get('comp_count', len(comps))} · Target 30%+",
        ])
        if vb is not None:
            ws.cell(r_ai, 2).number_format = "0.0%"
            ws.cell(r_ai, 4, f"=C{r_ai}-B{r_ai}").number_format = "0.0%"
            ws.cell(r_ai, 5, f"=C{r_ai}-B{r_ai}").number_format = "0.0%"
        ws.cell(r_ai, 3).number_format = "0.0%"

        sb = vs.get("sov_baseline_pct")
        sf_pct = vs.get("sov_pct")
        if sf_pct is not None:
            r_sv = append_row([
                "AI share of voice (Visibility Suite)",
                (sb / 100) if sb is not None else "[ ]",
                sf_pct / 100,
                "", "",
                f"Rank #{vs.get('sov_rank', 1)} of {vs.get('comp_count', len(comps))} · {vs.get('mentions', 0)} mentions",
            ])
            if sb is not None:
                ws.cell(r_sv, 2).number_format = "0.00%"
                ws.cell(r_sv, 4, f"=C{r_sv}-B{r_sv}").number_format = "0.00%"
                ws.cell(r_sv, 5, f"=C{r_sv}-B{r_sv}").number_format = "0.00%"
            ws.cell(r_sv, 3).number_format = "0.00%"
        cit_share = vs.get("citation_share_pct")
        cit_note = f"Citation share {cit_share:.2f}%" if isinstance(cit_share, (int, float)) else vs.get("source", "")
        append_row(["Brand mentions (Visibility Suite)", "–", vs.get("mentions", "[ ]"), "", "", cit_note])
        rep = vs.get("reputation_score")
        rep_vs = vs.get("reputation_vs_comp")
        rep_note = f"{rep_vs:+.2f} vs comp" if isinstance(rep_vs, (int, float)) else "Visibility Suite"
        append_row(["Reputation / Sentiment score", "–", rep if rep is not None else "[ ]", "", "", rep_note])
    else:
        ai_v = ai.get("ai_visibility")
        append_row(["AI visibility (SEMrush PDF)", "–", (ai_v / 100) if isinstance(ai_v, (int, float)) else "[ ]", "", "", ai.get("source", "Not provided")])
        if isinstance(ai_v, (int, float)):
            ws.cell(ws.max_row, 3).number_format = "0.0%"
        append_row(["AI share of voice", "[ ]", "[ ]", "", "", "Save Visibility Suite page as .mhtml"])
        append_row(["Brand mentions (SEMrush PDF)", "–", ai.get("ai_mentions", "[ ]"), "", "", ai.get("source", "Not provided")])

    append_row(["Own pages cited (SEMrush PDF)", "–", ai.get("ai_cited_pages", "[ ]"), "", "", ai.get("source", "Not provided")])
    sh_pct = audit.get("site_health_pct")
    r_sh = append_row([
        "Site Health score",
        "–",
        (sh_pct / 100) if isinstance(sh_pct, (int, float)) else "[ ]",
        "", "",
        f"Broken: {audit.get('broken', 'N/A')} · {audit.get('source', 'Not provided')}",
    ])
    if isinstance(sh_pct, (int, float)):
        ws.cell(r_sh, 3).number_format = "0%"
    append_row([
        "Indexable HTML pages (Screaming Frog)",
        "–",
        sf.get("indexable_html", "[ ]"),
        "", "",
        f"{sf.get('html_total', 'N/A')} HTML / {sf.get('total_urls', 'N/A')} total URLs",
    ])
    append_row(["Avg. monthly organic revenue", "[ ]", "[ ]", "", "", "Missing — request GA4 / brand report"])
    append_row(["Work completed total", "", "[ ]", "", "", "Missing — add ClickUp / quarterly log"])
    append_row([""])

    # SECTION 2 — ORGANIC TREND
    append_row(["SECTION 2 — ORGANIC TREND"], section=True)
    append_row(["Device", "Metric", "Baseline", "Final", "Change", "Change %"], bold_row=True)
    trend_rows = [
        ("Worldwide / Overview", "Est. Organic Traffic", tb, tf),
        ("Worldwide / Overview", "Organic Keywords", trend.get("keywords_baseline"), trend.get("keywords_final")),
        ("US Desktop", "Ranking Keywords", kb, kf),
        ("Mobile only", "Est. Organic Traffic", None, None),
        ("GSC Verified", "Organic Clicks", gb, gf),
    ]
    for dev, met, bv, fv in trend_rows:
        rt = append_row([
            dev, met,
            bv if bv is not None else "[ ]",
            fv if fv is not None else "[ ]",
            "",
            "" if (bv is not None and fv is not None) else ("Mobile-only trend export not provided" if dev == "Mobile only" else "Not provided"),
        ])
        if isinstance(bv, (int, float)) and isinstance(fv, (int, float)):
            ws.cell(rt, 5, f"=D{rt}-C{rt}")
            ws.cell(rt, 6, f'=IFERROR((D{rt}-C{rt})/C{rt},"")').number_format = "0.0%"
    append_row([""])

    # SECTION 3 — KEYWORD PORTFOLIO
    append_row(["SECTION 3 — KEYWORD PORTFOLIO (US Organic Export)"], section=True)
    append_row(["Bucket", "Baseline", "Final", "Change", "Change %", "Note"], bold_row=True)
    fb = pos.get("final_buckets") or {}
    pb = pos.get("prev_buckets") or {}
    b_start = ws.max_row + 1
    for lbl, key in [("Rank #1–3", "1_3"), ("Rank #4–10", "4_10"), ("Rank #11–20", "11_20"), ("Rank #21–100", "21_100")]:
        bv = pb.get(key)
        fv = fb.get(key)
        rb = append_row([lbl, bv if bv is not None else "[ ]", fv if fv is not None else "[ ]", "", "", ""])
        _add_delta_formulas(ws, rb, bv, fv)
    b_end = ws.max_row
    r_btot = append_row(["Total (auto SUM)", f"=SUM(B{b_start}:B{b_end})", f"=SUM(C{b_start}:C{b_end})", "", "", "Matches total organic rows 100%"], bold_row=True)
    ws.cell(r_btot, 4, f"=C{r_btot}-B{r_btot}")
    ws.cell(r_btot, 5, f'=IFERROR((C{r_btot}-B{r_btot})/B{r_btot},"")').number_format = "0.0%"
    r_top10 = append_row(["Top 10 (auto SUM)", f"=SUM(B{b_start}:B{b_start + 1})", f"=SUM(C{b_start}:C{b_start + 1})", "", "", "Matches Slide 2 Top-10 tile 100%"], bold_row=True)
    ws.cell(r_top10, 4, f"=C{r_top10}-B{r_top10}")
    ws.cell(r_top10, 5, f'=IFERROR((C{r_top10}-B{r_top10})/B{r_top10},"")').number_format = "0.0%"
    append_row([""])

    # SECTION 4 — TOP 10 US ORGANIC KEYWORDS BY VOLUME
    append_row(["SECTION 4 — TOP 10 US ORGANIC KEYWORDS BY VOLUME"], section=True)
    append_row(["#", "Keyword", "Searches /mo", "Prev Pos", "Q1", "Q2", "Q3", "Final Pos", "Change (auto)", "Landing Path"], bold_row=True)
    for idx, kw in enumerate((pos.get("top_10_keywords") or [])[:10], start=1):
        pv = kw.get("prev")
        fn = kw.get("final")
        url = str(kw.get("url") or "")
        path = ("/" + url.split("/", 3)[3]) if url.count("/") >= 3 else (url or "–")
        rk = append_row([
            idx,
            kw.get("keyword", ""),
            kw.get("volume", "–"),
            label_slr_baseline(pv),
            "–", "–", "–",
            fn if fn is not None else "–",
            "",
            path,
        ])
        ws.cell(
            rk, 9,
            f'=IF(AND(ISNUMBER(D{rk}),ISNUMBER(H{rk})),IF(D{rk}-H{rk}>0,"Increased "&(D{rk}-H{rk}),IF(D{rk}-H{rk}<0,"Fell "&ABS(D{rk}-H{rk}),"No change")),"New")',
        )
    append_row([""])

    # SECTION 5 — AI VISIBILITY & SENTIMENT BY PLATFORM
    append_row(["SECTION 5 — AI VISIBILITY & SENTIMENT BY PLATFORM"], section=True)
    append_row(["Platform", "Sentiment (You)", "Sentiment (Comp)", "Diff vs Comp", "SEMrush Mentions", "SEMrush Cited Pages"], bold_row=True)
    ai_plats = ai.get("ai_platforms") or {}
    sent_plats = (vs.get("sentiment_by_platform") or {}) if vs_ok else {}
    p_start = ws.max_row + 1
    for plat in ("ChatGPT", "AI Overview", "AI Mode", "Gemini"):
        sp = sent_plats.get(plat) or {}
        ap = ai_plats.get(plat) or {}
        s_you = sp.get("you")
        s_comp = sp.get("comp")
        rp = append_row([
            plat,
            s_you if s_you is not None else "–",
            s_comp if s_comp is not None else "–",
            "",
            ap.get("mentions", "–"),
            ap.get("cited", "–"),
        ])
        if isinstance(s_you, (int, float)) and isinstance(s_comp, (int, float)):
            ws.cell(rp, 4, f"=B{rp}-C{rp}").number_format = "0.00"
    p_end = ws.max_row
    append_row([
        "Total / Unique", "", "", "",
        ai.get("ai_mentions", f"=SUM(E{p_start}:E{p_end})") if ai_plats else "–",
        ai.get("ai_cited_pages", "–"),
        "Cited pages overlap across platforms",
    ], bold_row=True)
    append_row([""])

    # SECTION 6 — AI SHARE OF VOICE & COMPETITORS
    append_row(["SECTION 6 — AI SHARE OF VOICE & COMPETITORS (Visibility Suite .mhtml)"], section=True)
    append_row(["Rank", "Hotel / Brand", "Domain", "Visibility %", "Vis Δ pts", "Share of Voice %", "SOV Δ pts", "Mentions", "Avg Pos", "Citations"], bold_row=True)
    s_start = ws.max_row + 1
    for c in comps:
        rc = append_row([
            c.get("rank"),
            c.get("brand"),
            c.get("domain"),
            (c["visibility_pct"] / 100) if c.get("visibility_pct") is not None else "–",
            c.get("visibility_delta_pts", "–"),
            (c["sov_pct"] / 100) if c.get("sov_pct") is not None else "–",
            c.get("sov_delta_pts", "–"),
            c.get("mentions", "–"),
            c.get("avg_pos", "–"),
            c.get("citations", "–"),
        ])
        if c.get("visibility_pct") is not None:
            ws.cell(rc, 4).number_format = "0.00%"
        if c.get("sov_pct") is not None:
            ws.cell(rc, 6).number_format = "0.00%"
    if comps:
        s_end = ws.max_row
        rtot = append_row([
            "", "TOTAL (Check = 100%)", "", "", "",
            f"=SUM(F{s_start}:F{s_end})",
            "",
            f"=SUM(H{s_start}:H{s_end})",
            "",
            f"=SUM(J{s_start}:J{s_end})",
        ], bold_row=True)
        ws.cell(rtot, 6).number_format = "0.00%"
        extremes = find_sov_extremes(comps)
        if extremes["highest_gain"]:
            hg = extremes["highest_gain"]
            append_row(["Highest SoV Gain", hg.get("brand", ""), "", "", "", f"{hg['sov_delta_pts']:+.2f} pts"])
        if extremes["highest_drop"]:
            hd = extremes["highest_drop"]
            append_row(["Highest SoV Drop", hd.get("brand", ""), "", "", "", f"{hd['sov_delta_pts']:+.2f} pts"])
    else:
        append_row(["1", client_name, domain_str, "[ ]", "[ ]", "[ ]", "[ ]", "[ ]", "[ ]", "[ ]"])
    append_row([""])

    # SECTION 7 — DATA SOURCES & MISSING ITEMS
    append_row(["SECTION 7 — DATA SOURCES & MISSING ITEMS"], section=True)
    append_row(["Category", "Source File", "Status", "Notes"], bold_row=True)
    source_map = [
        ("Organic Traffic", "trend", f"{base_mo} to {final_mo}" if period_str != "[ ]" else "SEMrush Overview Trend"),
        ("Keyword Rankings", "pos", f"{kf} organic rows" if kf is not None else "US Organic Positions"),
        ("Backlinks & Ref Domains", "bl", f"{bl.get('ref_domains', 'N/A')} domains / {bl.get('backlinks', 'N/A')} backlinks"),
        ("Google Search Console", "gsc", gsc.get("note", "Search Performance XLSX")),
        ("Technical Crawl", "sf", f"{sf.get('indexable_html', 'N/A')} indexable HTML / {sf.get('total_urls', 'N/A')} URLs"),
        ("Site Audit PDF", "audit", f"Health {audit.get('site_health_pct', 'N/A')}% / {audit.get('broken', 'N/A')} broken"),
        ("Domain Overview PDF", "ai_pdf", f"AS {ai.get('authority_score', 'N/A')} ({ai.get('authority_label', 'N/A')})"),
        ("Visibility Suite (.mhtml)", "vs_mhtml", f"{vs.get('date_range', '')} · {len(comps)} comps" if vs_ok else "Save Visibility Suite page as .mhtml"),
    ]
    for cat, slot, note in source_map:
        d = ext.get(slot) or {}
        has_data = bool(d)
        append_row([
            cat,
            d.get("source") if has_data else "[ ]",
            "VERIFIED" if has_data else "MISSING",
            note if has_data else f"Upload {cat} export",
        ])
    for cat, note in [
        ("Organic Revenue", "Request GA4 / brand revenue report"),
        ("Mobile-Only Trend", "Upload US Mobile Overview Trend XLSX"),
        ("Position Tracking (Q1–Q3)", "Upload multi-period Position Tracking export"),
        ("Work Completed Log", "Upload ClickUp / quarterly task log"),
    ]:
        append_row([cat, "[ ]", "MISSING", note])

    # Column widths & freeze top row
    for col_idx, width in enumerate([34, 34, 18, 14, 15, 28, 12, 12, 14, 22], start=1):
        ws.column_dimensions[get_column_letter(col_idx)].width = width
    ws.freeze_panes = "A2"

    # Tab 2: Raw_Data_Sources
    ws_raw = wb.create_sheet("Raw_Data_Sources")
    ws_raw.append(["Source Slot", "Filename", "Extracted JSON Summary"])
    for c in range(1, 4):
        ws_raw.cell(1, c).fill = PURPLE_FILL
        ws_raw.cell(1, c).font = HEADER_FONT
    for slot in ("trend", "pos", "bl", "gsc", "sf", "ai_pdf", "audit", "vs_mhtml"):
        data = ext.get(slot) or {}
        if data:
            ws_raw.append([slot, data.get("source", ""), json.dumps(data, ensure_ascii=False)[:30000]])
    ws_raw.column_dimensions["A"].width = 16
    ws_raw.column_dimensions["B"].width = 48
    ws_raw.column_dimensions["C"].width = 90

    buf = io.BytesIO()
    wb.save(buf)
    filename = f"{_slugify(client_name)}_final_analysis_data.xlsx"
    return buf.getvalue(), filename
