"""Multi-tab Final Analysis Data (.xlsx) workbook generator (v5.9.0).

Matches the exact ``COPY_TO_AI`` + ``Raw_Data_Sources`` structure of the user's
reference Google Sheet ``Final Analysis data``, with live Excel/Sheets formulas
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

PURPLE_FILL = PatternFill("solid", fgColor="4B2E83")
SUBHDR_FILL = PatternFill("solid", fgColor="EDE9FE")
HEADER_FONT = Font(bold=True, color="FFFFFF", size=12)
SUBHDR_FONT = Font(bold=True, color="4B2E83", size=10)
BOLD_FONT = Font(bold=True, color="182230", size=10)


def _slugify(name: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", (name or "client").strip()).strip("_").lower()
    return slug or "client"


def build_analysis_sheet_bytes(
    *,
    client: str,
    domain: str = "",
    brand: str = "",
    extracted: Dict[str, Any] | None = None,
) -> tuple[bytes, str]:
    """Generate a live-formula .xlsx workbook ready to upload/open in Google Sheets."""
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

    client_name = (client or domain or "Client Property").strip()
    domain_str = (domain or "").strip() or "[ ]"
    comps = (vs.get("competitors") or []) if vs_ok else []
    comp_names = "; ".join(c["brand"] for c in comps if not c.get("is_you")) or "[ ]"

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "COPY_TO_AI"

    def append_row(vals: List[Any], *, section: bool = False, header: bool = False, bold_row: bool = False) -> int:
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

    append_row([f"{client_name.upper()} — FINAL SEO & AI VISIBILITY ANALYSIS DATA"], header=True)
    append_row([
        "INSTRUCTION FOR AI",
        "Use only the data in this sheet. Prepare copy-paste-ready slide text in screenshot order: Kicker, Headline, Chart Caption, WHAT THE DATA SHOWS, WHAT DOES THE DATA MEAN, Tables, Callouts, Source Line. Percentage-point changes = pts. Neutral band: ±5% (±2 pts AI). '–' = not measured, not zero. Do not invent missing values; use [ ] placeholders.",
    ])
    append_row(["Property", client_name])
    append_row(["URL", f"https://{domain_str}" if domain_str != "[ ]" else "[ ]"])
    append_row(["SEO baseline", trend.get("baseline_month") or "[ ]"])
    append_row(["SEO final", trend.get("final_month") or "[ ]"])
    append_row(["Visibility Suite range", vs.get("date_range") if vs_ok else "[ ]"])
    append_row(["Comp set", comp_names])
    append_row([""])

    append_row(["SECTION 1 — FINAL AT A GLANCE / DASHBOARD"], section=True)
    append_row(["Metric", "Baseline", "Final", "Change", "Change % / pts", "Basis / Note"], bold_row=True)
    r_tr = append_row(["Est. organic traffic (SEMrush)", trend.get("traffic_baseline", "[ ]"), trend.get("traffic_final", "[ ]"), "", "", trend.get("source", "Not provided")])
    if trend.get("traffic_baseline") is not None and trend.get("traffic_final") is not None:
        ws.cell(r_tr, 4, f"=C{r_tr}-B{r_tr}")
        ws.cell(r_tr, 5, f'=IFERROR((C{r_tr}-B{r_tr})/B{r_tr},"")').number_format = "0.0%"

    r_gsc = append_row(["GSC organic clicks", gsc.get("baseline_clicks", "[ ]"), gsc.get("final_clicks", "[ ]"), "", "", gsc.get("source", "Not provided")])
    if gsc.get("baseline_clicks") is not None and gsc.get("final_clicks") is not None:
        ws.cell(r_gsc, 4, f"=C{r_gsc}-B{r_gsc}")
        ws.cell(r_gsc, 5, f'=IFERROR((C{r_gsc}-B{r_gsc})/B{r_gsc},"")').number_format = "0.0%"

    r_kw = append_row(["Ranking keywords (US organic)", pos.get("organic_total_prev", "[ ]"), pos.get("organic_total_final", "[ ]"), "", "", pos.get("source", "Not provided")])
    if pos.get("organic_total_prev") is not None and pos.get("organic_total_final") is not None:
        ws.cell(r_kw, 4, f"=C{r_kw}-B{r_kw}")
        ws.cell(r_kw, 5, f'=IFERROR((C{r_kw}-B{r_kw})/B{r_kw},"")').number_format = "0.0%"

    r_t10 = append_row(["Top-10 keywords (#1–3 + #4–10)", pos.get("top10_prev", "[ ]"), pos.get("top10_final", "[ ]"), "", "", "Sum of Rank #1–3 + #4–10"])
    if pos.get("top10_prev") is not None and pos.get("top10_final") is not None:
        ws.cell(r_t10, 4, f"=C{r_t10}-B{r_t10}")
        ws.cell(r_t10, 5, f'=IFERROR((C{r_t10}-B{r_t10})/B{r_t10},"")').number_format = "0.0%"

    append_row(["Referring domains (snapshot)", "–", bl.get("ref_domains", "[ ]"), "", "", bl.get("source", "Not provided")])
    append_row(["Backlinks (snapshot)", "–", bl.get("backlinks", "[ ]"), "", "", bl.get("source", "Not provided")])
    append_row(["Authority Score (SEMrush)", "–", ai.get("authority_score", "[ ]"), "", "", ai.get("authority_label", "Not provided")])
    if vs_ok:
        r_ai = append_row(["AI visibility (Visibility Suite)", vs["visibility_baseline_pct"] / 100, vs["visibility_pct"] / 100, "", "", f"Rank #{vs.get('visibility_rank', 1)} of {vs.get('comp_count', len(comps))}"])
        ws.cell(r_ai, 2).number_format = "0.0%"
        ws.cell(r_ai, 3).number_format = "0.0%"
        ws.cell(r_ai, 4, f"=C{r_ai}-B{r_ai}").number_format = "0.0%"
        r_sv = append_row(["AI share of voice (Visibility Suite)", vs["sov_baseline_pct"] / 100, vs["sov_pct"] / 100, "", "", f"{vs.get('mentions', 0)} mentions"])
        ws.cell(r_sv, 2).number_format = "0.00%"
        ws.cell(r_sv, 3).number_format = "0.00%"
        ws.cell(r_sv, 4, f"=C{r_sv}-B{r_sv}").number_format = "0.00%"
        append_row(["Reputation / Sentiment score", "–", vs.get("reputation_score", "[ ]"), "", "", f"{vs.get('reputation_vs_comp', 0):+.2f} vs comp"])
    else:
        append_row(["AI visibility (SEMrush PDF)", "–", ai.get("ai_visibility", "[ ]"), "", "", ai.get("source", "Not provided")])
        append_row(["AI share of voice", "[ ]", "[ ]", "", "", "Save Visibility Suite page as .mhtml"])
    append_row(["Site Health score", "–", audit.get("site_health_pct", "[ ]"), "", "", f"Broken: {audit.get('broken', 'N/A')}"])
    append_row(["Indexable HTML pages", "–", sf.get("indexable_html", "[ ]"), "", "", f"Total URLs: {sf.get('total_urls', 'N/A')}"])
    append_row(["Avg. monthly organic revenue", "[ ]", "[ ]", "", "", "Missing — request GA4 / brand report"])
    append_row(["Work completed total", "", "[ ]", "", "", "Missing — add ClickUp / quarterly log"])
    append_row([""])

    append_row(["SECTION 2 — KEYWORD PORTFOLIO"], section=True)
    append_row(["Bucket", "Baseline", "Final", "Change", "Change %", "Note"], bold_row=True)
    fb = pos.get("final_buckets") or {}
    pb = pos.get("prev_buckets") or {}
    b_start = ws.max_row + 1
    for lbl, key in [("Rank #1–3", "1_3"), ("Rank #4–10", "4_10"), ("Rank #11–20", "11_20"), ("Rank #21–100", "21_100")]:
        bv = pb.get(key)
        fv = fb.get(key)
        rb = append_row([lbl, bv if bv is not None else "[ ]", fv if fv is not None else "[ ]", "", "", ""])
        if bv is not None and fv is not None:
            ws.cell(rb, 4, f"=C{rb}-B{rb}")
            ws.cell(rb, 5, f'=IFERROR((C{rb}-B{rb})/B{rb},"")').number_format = "0.0%"
    b_end = ws.max_row
    r_btot = append_row(["Total (auto SUM)", f"=SUM(B{b_start}:B{b_end})", f"=SUM(C{b_start}:C{b_end})", "", "", "Reconciles with Slide 2"], bold_row=True)
    ws.cell(r_btot, 4, f"=C{r_btot}-B{r_btot}")
    ws.cell(r_btot, 5, f'=IFERROR((C{r_btot}-B{r_btot})/B{r_btot},"")').number_format = "0.0%"
    append_row([""])

    append_row(["SECTION 3 — TOP 10 US ORGANIC KEYWORDS"], section=True)
    append_row(["#", "Keyword", "Searches /mo", "Prev Pos", "Final Pos", "Change (auto)", "Landing Path"], bold_row=True)
    for idx, kw in enumerate((pos.get("top_10_keywords") or [])[:10], start=1):
        pv = kw.get("prev")
        fn = kw.get("final")
        url = str(kw.get("url") or "")
        path = ("/" + url.split("/", 3)[3]) if url.count("/") >= 3 else (url or "–")
        rk = append_row([idx, kw.get("keyword", ""), kw.get("volume", "–"), pv if pv is not None else "–", fn if fn is not None else "–", "", path])
        ws.cell(rk, 6, f'=IF(AND(ISNUMBER(D{rk}),ISNUMBER(E{rk})),IF(D{rk}-E{rk}>0,"Increased "&(D{rk}-E{rk}),IF(D{rk}-E{rk}<0,"Fell "&ABS(D{rk}-E{rk}),"No change")),"New")')
    append_row([""])

    append_row(["SECTION 4 — AI SHARE OF VOICE & COMPETITORS"], section=True)
    append_row(["Rank", "Hotel / Brand", "Domain", "Visibility %", "Vis Δ pts", "Share of Voice %", "SOV Δ pts", "Mentions", "Citations"], bold_row=True)
    s_start = ws.max_row + 1
    for c in comps:
        rc = append_row([
            c.get("rank"), c.get("brand"), c.get("domain"),
            (c["visibility_pct"] / 100) if c.get("visibility_pct") is not None else "–",
            c.get("visibility_delta_pts", "–"),
            (c["sov_pct"] / 100) if c.get("sov_pct") is not None else "–",
            c.get("sov_delta_pts", "–"),
            c.get("mentions", "–"),
            c.get("citations", "–"),
        ])
        if c.get("visibility_pct") is not None:
            ws.cell(rc, 4).number_format = "0.00%"
        if c.get("sov_pct") is not None:
            ws.cell(rc, 6).number_format = "0.00%"
    if comps:
        s_end = ws.max_row
        rt = append_row(["", "TOTAL (Check = 100%)", "", "", "", f"=SUM(F{s_start}:F{s_end})", "", f"=SUM(H{s_start}:H{s_end})", f"=SUM(I{s_start}:I{s_end})"], bold_row=True)
        ws.cell(rt, 6).number_format = "0.00%"
    else:
        append_row(["1", client_name, domain_str, "[ ]", "[ ]", "[ ]", "[ ]", "[ ]", "[ ]"])

    # Column widths & freeze top row
    for col_idx, width in enumerate([34, 34, 18, 14, 15, 28, 22, 12, 12, 14], start=1):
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
