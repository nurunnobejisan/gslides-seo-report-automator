#!/usr/bin/env python3
"""One-command reusable SEO report builder for ANY client website (v5.1.0).

Scans a folder (e.g. ~/Downloads) for exported SEMrush/GSC/Screaming Frog/PDF files,
extracts verified metrics without fabricating missing values, writes a complete
client JSON, populates a copied Cogwheel Google Slides deck via --target-url,
and verifies the finished deck with verify_deck.py.

Usage:
  python3 auto_build_report.py \
    --client "Hotel La Jolla" \
    --domain "hotellajolla.com" \
    --brand "CURIO COLLECTION BY HILTON" \
    --data-dir ~/Downloads \
    --target-url "https://docs.google.com/presentation/d/<COPY_ID>/edit"
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

from metrics import compute_change, format_signed_pct
from verify_deck import verify_presentation


def _find_latest(folder: Path, patterns: List[str]) -> Optional[Path]:
    matches: List[Path] = []
    for pat in patterns:
        matches.extend(folder.glob(pat))
    matches = [p for p in matches if p.is_file()]
    if not matches:
        return None
    return max(matches, key=lambda p: p.stat().st_mtime)


def extract_overview_trend(xlsx_path: Path) -> Dict[str, Any]:
    import openpyxl

    wb = openpyxl.load_workbook(xlsx_path, read_only=True, data_only=True)
    try:
        ws = wb[wb.sheetnames[0]]
        rows = list(ws.iter_rows(values_only=True))
    finally:
        wb.close()

    if not rows:
        return {}
    headers = [str(h) if h is not None else "" for h in rows[0]]
    month_cols = [(i, h) for i, h in enumerate(headers) if re.match(r"^\d{4}-\d{2}$", h)]
    if len(month_cols) < 2:
        return {}

    final_idx, final_month = month_cols[-1]
    base_idx, base_month = month_cols[max(0, len(month_cols) - 13)]

    def _to_num(v: Any) -> float:
        try:
            return float(str(v).replace(",", "").strip()) if v is not None and str(v).strip() != "" else 0.0
        except ValueError:
            return 0.0

    # Keep up to last 24 months for the Slide 3 dual-chart visual
    view_cols = month_cols[-24:]
    view_months = [h for _, h in view_cols]
    view_base_pos = next((k for k, (ci, _) in enumerate(view_cols) if ci == base_idx), max(0, len(view_cols) - 13))
    view_final_pos = len(view_cols) - 1

    out: Dict[str, Any] = {
        "source": xlsx_path.name,
        "baseline_month": base_month,
        "final_month": final_month,
        "months": view_months,
        "baseline_idx": view_base_pos,
        "final_idx": view_final_pos,
    }
    bucket_series: Dict[str, List[float]] = {}
    bucket_aliases = {
        "top 3": "top_3",
        "1-3": "top_3",
        "4-10": "4_10",
        "11-20": "11_20",
        "21-50": "21_50",
        "51-100": "51_100",
        "serp features": "serp_features",
    }
    for r in rows[1:]:
        metric = str(r[2] or "").strip().lower()
        if metric == "organic traffic":
            out["traffic_baseline"] = r[base_idx]
            out["traffic_final"] = r[final_idx]
            out["traffic_series"] = [_to_num(r[ci]) for ci, _ in view_cols]
        elif metric == "organic keywords":
            out["keywords_baseline"] = r[base_idx]
            out["keywords_final"] = r[final_idx]
            out["keywords_series"] = [_to_num(r[ci]) for ci, _ in view_cols]
        elif metric in bucket_aliases:
            bucket_series[bucket_aliases[metric]] = [_to_num(r[ci]) for ci, _ in view_cols]
    if bucket_series:
        out["kw_buckets_series"] = bucket_series
    return out


def extract_organic_positions(xlsx_path: Path) -> Dict[str, Any]:
    import openpyxl

    wb = openpyxl.load_workbook(xlsx_path, read_only=True, data_only=True)
    try:
        ws = wb[wb.sheetnames[0]]
        rows = list(ws.iter_rows(values_only=True))
    finally:
        wb.close()

    if not rows:
        return {}
    hdr = [str(h or "").strip() for h in rows[0]]
    idx = {name: i for i, name in enumerate(hdr)}
    if "Keyword" not in idx or "Position" not in idx:
        return {}

    i_kw, i_pos = idx["Keyword"], idx["Position"]
    i_prev = idx.get("Previous position")
    i_vol = idx.get("Search Volume")
    i_url = idx.get("URL")
    i_type = idx.get("Position Type")

    org = []
    for r in rows[1:]:
        if i_type is not None and str(r[i_type] or "").strip().lower() != "organic":
            continue
        if isinstance(r[i_pos], (int, float)):
            org.append(r)

    def _bucket(rows_in, col_idx, lo, hi):
        if col_idx is None:
            return 0
        return sum(
            1 for r in rows_in if isinstance(r[col_idx], (int, float)) and lo <= r[col_idx] <= hi
        )

    final_b = {
        "1_3": _bucket(org, i_pos, 1, 3),
        "4_10": _bucket(org, i_pos, 4, 10),
        "11_20": _bucket(org, i_pos, 11, 20),
        "21_100": _bucket(org, i_pos, 21, 100),
    }
    prev_b = {
        "1_3": _bucket(org, i_prev, 1, 3),
        "4_10": _bucket(org, i_prev, 4, 10),
        "11_20": _bucket(org, i_prev, 11, 20),
        "21_100": _bucket(org, i_prev, 21, 100),
    }

    seen = set()
    top_keywords: List[Dict[str, Any]] = []
    for r in sorted(org, key=lambda x: float(x[i_pos])):
        kw = str(r[i_kw] or "").strip()
        if kw.lower() in seen or not kw:
            continue
        seen.add(kw.lower())
        top_keywords.append(
            {
                "keyword": kw,
                "volume": int(r[i_vol]) if i_vol is not None and isinstance(r[i_vol], (int, float)) else None,
                "prev": int(r[i_prev]) if i_prev is not None and isinstance(r[i_prev], (int, float)) else None,
                "final": int(r[i_pos]),
                "url": str(r[i_url] or "") if i_url is not None else "",
            }
        )
    top_keywords.sort(key=lambda x: x["volume"] or 0, reverse=True)

    return {
        "source": xlsx_path.name,
        "organic_total_final": sum(final_b.values()),
        "organic_total_prev": sum(prev_b.values()),
        "top10_final": final_b["1_3"] + final_b["4_10"],
        "top10_prev": prev_b["1_3"] + prev_b["4_10"],
        "final_buckets": final_b,
        "prev_buckets": prev_b,
        "top_10_keywords": top_keywords[:10],
    }


def extract_backlinks(xlsx_path: Path) -> Dict[str, Any]:
    from collections import Counter
    import openpyxl

    wb = openpyxl.load_workbook(xlsx_path, read_only=True, data_only=True)
    try:
        ws = wb[wb.sheetnames[0]]
        rows = list(ws.iter_rows(values_only=True))
    finally:
        wb.close()

    if len(rows) <= 1:
        return {}

    hdr = [str(h or "").strip().lower() for h in rows[0]]
    i_as = next((i for i, h in enumerate(hdr) if "ascore" in h or "authority" in h), None)
    i_bl = next((i for i, h in enumerate(hdr) if h == "backlinks"), 2)
    i_first = next((i for i, h in enumerate(hdr) if "first seen" in h), None)
    i_last = next((i for i, h in enumerate(hdr) if "last seen" in h), None)

    ref_domains = len(rows) - 1
    backlinks = sum(
        int(r[i_bl]) for r in rows[1:] if len(r) > i_bl and r[i_bl] is not None and str(r[i_bl]).isdigit()
    )
    out: Dict[str, Any] = {"source": xlsx_path.name, "ref_domains": ref_domains, "backlinks": backlinks}

    # Real monthly New & Lost Referring Domains (AS 6+) from First seen / Last seen dates
    if i_first is not None and i_last is not None:
        def _ym(v: Any) -> str:
            s = str(v or "").strip()
            m = re.match(r"^(\d{4}-\d{2})", s)
            return m.group(1) if m else ""

        new_counts: Counter = Counter()
        lost_counts: Counter = Counter()
        as6_rows = []
        max_ym = ""
        for r in rows[1:]:
            if i_as is not None and len(r) > i_as:
                try:
                    if float(r[i_as] or 0) < 6:
                        continue
                except (TypeError, ValueError):
                    continue
            fs = _ym(r[i_first]) if len(r) > i_first else ""
            ls = _ym(r[i_last]) if len(r) > i_last else ""
            if fs:
                new_counts[fs] += 1
                if fs > max_ym:
                    max_ym = fs
            if ls:
                if ls > max_ym:
                    max_ym = ls
            as6_rows.append((fs, ls))

        if max_ym:
            # Build 12-month window ending at max_ym
            y, m = int(max_ym[:4]), int(max_ym[5:7])
            months = []
            for k in range(11, -1, -1):
                mm = m - k
                yy = y
                while mm <= 0:
                    mm += 12
                    yy -= 1
                months.append(f"{yy:04d}-{mm:02d}")
            window_start = months[0]
            # Baseline month = month immediately prior to window_start
            by, bm = int(window_start[:4]), int(window_start[5:7])
            bm -= 1
            if bm <= 0:
                bm = 12
                by -= 1
            baseline_month = f"{by:04d}-{bm:02d}"

            baseline_count = 0
            for fs, ls in as6_rows:
                if ls and ls < max_ym:
                    lost_counts[ls] += 1
                if fs and fs < window_start and (not ls or ls >= window_start):
                    baseline_count += 1

            out["new_lost_monthly"] = {
                "min_as": 6,
                "baseline_month": baseline_month,
                "baseline_count": baseline_count,
                "months": months,
                "new": [int(new_counts[mo]) for mo in months],
                "lost": [int(lost_counts[mo]) for mo in months],
            }
    return out


def extract_gsc_clicks(xlsx_path: Path) -> Dict[str, Any]:
    import openpyxl

    wb = openpyxl.load_workbook(xlsx_path, read_only=True, data_only=True)
    try:
        if "Chart" not in wb.sheetnames:
            return {}
        rows = list(wb["Chart"].iter_rows(values_only=True))
    finally:
        wb.close()

    if len(rows) < 4:
        return {}
    # Pick earliest full month in the last 13 rows and latest full month (skip partial final row)
    data_rows = [r for r in rows[1:] if r and r[0] and isinstance(r[1], (int, float))]
    if len(data_rows) < 2:
        return {}
    latest_full = data_rows[-2] if len(data_rows) >= 3 else data_rows[-1]
    base_row = data_rows[max(0, len(data_rows) - 14)]
    return {
        "source": xlsx_path.name,
        "baseline_range": str(base_row[0]),
        "baseline_clicks": int(base_row[1]),
        "final_range": str(latest_full[0]),
        "final_clicks": int(latest_full[1]),
    }


def extract_screaming_frog(csv_path: Path) -> Dict[str, Any]:
    with csv_path.open(encoding="utf-8-sig", errors="replace") as f:
        rows = list(csv.DictReader(f))
    html_rows = [r for r in rows if "text/html" in (r.get("Content Type") or "").lower()]
    idx_rows = [r for r in html_rows if (r.get("Indexability") or "").strip().lower() == "indexable"]
    return {
        "source": csv_path.name,
        "total_urls": len(rows),
        "html_urls": len(html_rows),
        "indexable_html": len(idx_rows),
    }


def extract_domain_overview_pdf(pdf_path: Path) -> Dict[str, Any]:
    import fitz

    doc = fitz.open(str(pdf_path))
    try:
        text = doc[0].get_text("text")
    finally:
        doc.close()

    out: Dict[str, Any] = {"source": pdf_path.name}
    m_ai = re.search(
        r"Dec\s+\d{1,2},\s+\d{4}\s*\n(\d+)\n(\d+)\n(\d+)\n"
        r"(\d+)\n(\d+)\n(\d+)\n(\d+)\n(\d+)\n(\d+)\n(\d+)\n(\d+)\n"
        r"(\d+)\n([A-Za-z ]+)\n([\d.]+K?)\n(\d+)\n([\d.]+K?)\n(\d+%)\n([\d.]+K?)\n(\d+)\n([\d.]+K?)",
        text,
    )
    if m_ai:
        out["ai_visibility"] = int(m_ai.group(1))
        out["ai_mentions"] = int(m_ai.group(2))
        out["ai_cited_pages"] = int(m_ai.group(3))
        out["ai_platforms"] = {
            "ChatGPT": {"mentions": int(m_ai.group(4)), "cited": int(m_ai.group(5))},
            "AI Overview": {"mentions": int(m_ai.group(6)), "cited": int(m_ai.group(7))},
            "AI Mode": {"mentions": int(m_ai.group(8)), "cited": int(m_ai.group(9))},
            "Gemini": {"mentions": int(m_ai.group(10)), "cited": int(m_ai.group(11))},
        }
        out["authority_score"] = int(m_ai.group(12))
        out["authority_label"] = m_ai.group(13).strip()
    else:
        m_simple = re.search(
            r"AI Search\s+AI Visibility\s+Mentions\s+Cited Pages.*?\n(\d+)\n(\d+)\n(\d+)",
            text,
            re.S,
        )
        if m_simple:
            out["ai_visibility"] = int(m_simple.group(1))
            out["ai_mentions"] = int(m_simple.group(2))
            out["ai_cited_pages"] = int(m_simple.group(3))

    if "authority_score" not in out:
        m_as = re.search(r"\n(\d{1,3})\n(?:Good|Fair|Poor|Very Good|Excellent|Strong)\b", text)
        if m_as:
            out["authority_score"] = int(m_as.group(1))
    return out


def extract_site_audit_pdf(pdf_path: Path) -> Dict[str, Any]:
    import fitz

    doc = fitz.open(str(pdf_path))
    try:
        text = doc[0].get_text("text")
    finally:
        doc.close()

    out: Dict[str, Any] = {"source": pdf_path.name}
    m_health = re.search(r"Site Health\s+(\d+)%", text)
    if m_health:
        out["site_health_pct"] = int(m_health.group(1))
    m_broken = re.search(r"Broken:\s*(\d+)", text)
    if m_broken:
        out["broken"] = int(m_broken.group(1))
    return out


def extract_visibility_suite_html(html_text: str, source_name: str) -> Dict[str, Any]:
    """Extract real AI visibility, Sentiment, Prompt Wins & Competitor SoV from Visibility Suite HTML/MHTML."""
    clean = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", html_text or "", flags=re.S | re.I)
    clean = re.sub(r"<[^>]+>", "\n", clean)
    clean = clean.replace("&amp;", "&").replace("&nbsp;", " ")
    lines = [re.sub(r"\s+", " ", ln).strip() for ln in clean.splitlines()]
    lines = [ln for ln in lines if ln]

    if len(lines) < 15 or ("Visibility" not in lines and "Share of Voice" not in lines):
        return {
            "source": source_name,
            "empty_spa_shell": True,
            "warning": "HTML file has no rendered metrics (empty SPA shell). Save page as Webpage, Single File (.mhtml).",
        }

    out: Dict[str, Any] = {"source": source_name}
    joined = "\n".join(lines)

    # Property & date range right after "Cogwheel Marketing" or before "Competitors"
    for i, ln in enumerate(lines):
        if re.match(r"^[A-Z][a-z]{2}\s+\d{1,2}\s*[–-]\s*\d{1,2},\s*\d{4}$", ln):
            out.setdefault("date_range", ln)
            if i > 0 and "property_name" not in out and lines[i - 1] not in ("Competitors", "Overview"):
                out["property_name"] = lines[i - 1]

    m_vis = re.search(r"Visibility\n([\d.]+)%\n(?:#(\d+)\s+of\s+(\d+)\n)?([+\-−]?[\d.]+)\s*pt", joined)
    if m_vis:
        out["visibility_pct"] = float(m_vis.group(1))
        if m_vis.group(2) and m_vis.group(3):
            out["visibility_rank"] = int(m_vis.group(2))
            out["comp_count"] = int(m_vis.group(3))
        out["visibility_delta_pts"] = float(m_vis.group(4).replace("−", "-"))
        out["visibility_baseline_pct"] = round(out["visibility_pct"] - out["visibility_delta_pts"], 2)

    m_sov = re.search(r"Share of Voice\n(?:i\n)?([\d.]+)%\n([+\-−]?[\d.]+)\s*pt\n([\d.]+)%\s*citation share\s*·\s*([\d,]+)\s*mentions", joined)
    if m_sov:
        out["sov_pct"] = float(m_sov.group(1))
        out["sov_delta_pts"] = float(m_sov.group(2).replace("−", "-"))
        out["sov_baseline_pct"] = round(out["sov_pct"] - out["sov_delta_pts"], 2)
        out["citation_share_pct"] = float(m_sov.group(3))
        out["mentions"] = int(m_sov.group(4).replace(",", ""))

    m_wins = re.search(r"Prompt Wins\n([\d.]+)%\n(\d+)\s*Wins\s*·\s*(\d+)\s*Ties\s*·\s*(\d+)\s*Losses", joined)
    if m_wins:
        out["prompt_wins_pct"] = float(m_wins.group(1))
        out["prompt_wins"] = int(m_wins.group(2))
        out["prompt_ties"] = int(m_wins.group(3))
        out["prompt_losses"] = int(m_wins.group(4))

    m_rep = re.search(r"Reputation & Recs\n([\d.]+)\n([+\-−]?[\d.]+)\s*vs comp\n([\d.]+)%\s*rec", joined)
    if m_rep:
        out["reputation_score"] = float(m_rep.group(1))
        out["reputation_vs_comp"] = float(m_rep.group(2).replace("−", "-"))
        out["rec_pct"] = float(m_rep.group(3))

    m_prompts = re.search(r"\nPrompts\n(\d+)\n", joined)
    if m_prompts:
        out["prompts_count"] = int(m_prompts.group(1))

    # Sentiment by Platform (You / Comp)
    sent_platforms: Dict[str, Dict[str, float]] = {}
    if "Sentiment by Platform" in lines:
        si = lines.index("Sentiment by Platform")
        window = lines[si : si + 30]
        for j, wln in enumerate(window):
            if wln in ("AI Mode", "AI Overview", "ChatGPT", "Gemini") and j + 3 < len(window) and window[j + 2] == "/":
                try:
                    sent_platforms[wln] = {"you": float(window[j + 1]), "comp": float(window[j + 3])}
                except ValueError:
                    pass
    if sent_platforms:
        out["sentiment_by_platform"] = sent_platforms

    # Competitor table rows starting after "Citations" header
    competitors: List[Dict[str, Any]] = []
    if "Citations" in lines:
        start = len(lines) - 1 - lines[::-1].index("Citations") + 1
        i = start
        while i < len(lines):
            if not re.match(r"^\d+$", lines[i]):
                i += 1
                continue
            rank = int(lines[i])
            i += 1
            if i >= len(lines):
                break
            brand_name = lines[i]
            i += 1
            is_you = False
            if i < len(lines) and lines[i] == "You":
                is_you = True
                i += 1
            domain_val = lines[i] if i < len(lines) and "." in lines[i] else ""
            if domain_val:
                i += 1
            # Consume up to 12 metric fields (vis, vis_d, sov, sov_d, mentions, answer%, avg_pos, rec%, 3 sentiment counts, citations)
            vals: List[str] = []
            while i < len(lines) and len(vals) < 12:
                if len(vals) >= 8 and re.match(r"^\d+$", lines[i]) and i + 1 < len(lines) and re.search(r"[A-Za-z]{3,}", lines[i + 1]) and not lines[i + 1].endswith("answers"):
                    break
                vals.append(lines[i])
                i += 1
            if len(vals) >= 5:
                def _pf(s: str) -> Optional[float]:
                    m = re.search(r"([+\-−]?\d+(?:\.\d+)?)", (s or "").replace(",", ""))
                    return float(m.group(1).replace("−", "-")) if m else None
                competitors.append({
                    "rank": rank,
                    "brand": brand_name,
                    "is_you": is_you,
                    "domain": domain_val,
                    "visibility_pct": _pf(vals[0]),
                    "visibility_delta_pts": _pf(vals[1]),
                    "sov_pct": _pf(vals[2]),
                    "sov_delta_pts": _pf(vals[3]),
                    "mentions": int(_pf(vals[4])) if _pf(vals[4]) is not None else None,
                    "answer_share": vals[5] if len(vals) > 5 else "",
                    "avg_pos": _pf(vals[6]) if len(vals) > 6 else None,
                    "rec_pct": _pf(vals[7]) if len(vals) > 7 else None,
                    "citations": int(_pf(vals[-1])) if _pf(vals[-1]) is not None else None,
                })
    if competitors:
        out["competitors"] = competitors
        you_row = next((c for c in competitors if c.get("is_you")), None)
        if you_row and "sov_rank" not in out:
            out["sov_rank"] = you_row["rank"]
            out["comp_count"] = len(competitors)

    return out


def extract_visibility_suite_mhtml(file_path: Path) -> Dict[str, Any]:
    """Read a Chrome 'Webpage, Single File (.mhtml)' or rendered .html Visibility Suite export."""
    import email

    raw = file_path.read_bytes()
    lower = file_path.name.lower()
    if lower.endswith(".mhtml") or lower.endswith(".mht"):
        msg = email.message_from_bytes(raw)
        html_parts = [
            (part.get_payload(decode=True) or b"").decode("utf-8", errors="replace")
            for part in msg.walk()
            if part.get_content_type() == "text/html"
        ]
        html_text = html_parts[0] if html_parts else ""
    else:
        html_text = raw.decode("utf-8", errors="replace")
    return extract_visibility_suite_html(html_text, file_path.name)


def build_scoped_replacements(
    *,
    client: str,
    domain: str,
    brand: str,
    trend: Dict[str, Any],
    pos: Dict[str, Any],
    bl: Dict[str, Any],
    gsc: Dict[str, Any],
    sf: Dict[str, Any],
    audit: Dict[str, Any],
    ai_pdf: Dict[str, Any],
    vs_mhtml: Dict[str, Any] | None = None,
) -> List[Dict[str, Any]]:
    """Build collision-free, slide-scoped Google Slides replaceAllText ops (v5.4.0).

    Every short numeric replacement is strictly scoped via ``pages`` (mapped to
    Google Slides API ``pageObjectIds``) so numbers like ``96`` or ``71`` never
    corrupt unrelated values such as ``2,696`` or ``Above Average · 71``.
    """
    ops: List[Dict[str, Any]] = []

    def add(find: str, replace: str, pages: List[str] | None = None) -> None:
        if find and find != replace:
            entry: Dict[str, Any] = {"find": str(find), "replace": str(replace)}
            if pages:
                entry["pages"] = list(pages)
            ops.append(entry)

    # Global brand / template label cleanup (long unambiguous strings only)
    add("EXAMPLE · DUMMY DATA · OLD BASELINE", "FINAL REPORT")
    add("EXAMPLE · DUMMY DATA", "FINAL REPORT")
    add(" · DUMMY DATA", "")
    add("BRAND.COM · SHERATON (MARRIOTT)", f"VANITY.COM · {brand}")
    add("SHERATON FORT WORTH DOWNTOWN HOTEL", client)
    add("Sheraton Fort Worth Downtown", client)
    add("marriott.com · Sheraton Fort Worth Downtown Hotel pages", f"{domain} · Vanity Domain")
    add("marriott.com hotel pages · Brand.com", f"{domain} · Vanity Domain")
    add("Google site: search of the marriott.com folder · no GA4", f"SEMrush Site Audit & Screaming Frog ({domain})")
    add("Marriott brand reporting", "Not provided (GSC/SEMrush only)")
    vs = vs_mhtml if isinstance(vs_mhtml, dict) and vs_mhtml.get("visibility_pct") is not None else {}
    vs_others = [c for c in (vs.get("competitors") or []) if not c.get("is_you")] if vs else []
    if vs_others:
        for old_c, real_c in zip(["Omni Fort Worth Hotel", "Worthington Renaissance", "Hilton Fort Worth"], vs_others):
            add(old_c, real_c["brand"])
        add("Omni Fort Worth", vs_others[0]["brand"])
        add("Omni, Worthington, Hilton", ", ".join(c["brand"] for c in vs_others))
    else:
        add("Omni Fort Worth Hotel", "Comp set N/A (not exported)")
        add("Worthington Renaissance", "Comp set N/A (not exported)")
        add("Hilton Fort Worth", "Comp set N/A (not exported)")
        add("Omni Fort Worth", "Comp set N/A")
        add("Omni, Worthington, Hilton", "Comp set not provided")
    add("Comp set est. organic traffic: −4% over the same period (slide 3).", "Comp set organic trend: NOT AVAILABLE (no competitor exports provided).")
    add("over the same period: −4%.", "over the same period: NOT AVAILABLE.")
    add("The largest change was in Mar 2026, when the updated meetings & events page went live.", "Monthly spike commentary requires channel/GA4 notes before final delivery.")
    add("[insert of VERY short analysis of what the gains (or losses) means to the hotel for visibility and what needs to be done to keep them.]", f"Summary derived strictly from verified {domain} exports. Add channel commentary before final delivery.")
    add("Brand.com vs vanity site (A3) is left out: this hotel has only a brand.com site.", f"Measured directly on {domain}; missing sources are labeled NOT AVAILABLE.")

    # Slide 1–2 periods / organic revenue (never fabricated)
    base_lbl = trend.get("baseline_month") or "Baseline"
    final_lbl = trend.get("final_month") or "Final"
    if trend.get("baseline_month") and trend.get("final_month"):
        add("October 15, 2025 – October 15, 2026", f"{base_lbl} – {final_lbl}")
        add("Oct 15, 2025 – Oct 15, 2026", f"{base_lbl} – {final_lbl}")
        add("Data as of Oct 15, 2026", f"Data period: {base_lbl} – {final_lbl}")
        add("October 15, 2025", base_lbl, ["p16"])
        add("October 15, 2026", final_lbl, ["p16"])
        add("Oct 15, 2025", base_lbl, ["p16"])
        add("Oct 15, 2026", final_lbl, ["p16"])

    add("$39.6K", "N/A", ["p2"])
    add("Baseline $38.1K", "Not provided", ["p2"])
    add("● +$1.5K (+4%)", "● NOT AVAILABLE", ["p2"])
    add("1st of 4", "N/A", ["p2", "p9", "p12"])
    add("Baseline 3rd of 4", "No comp set exported", ["p2"])
    add("▲ +2 places", "● NOT AVAILABLE", ["p2"])
    add("6 of 10", "N/A", ["p2"])
    add("Baseline 3 of 10", "No Position Tracking export", ["p2"])
    add("▲ +3", "● N/A", ["p2"])

    # Traffic (p2, p3, p4)
    if trend.get("traffic_baseline") is not None and trend.get("traffic_final") is not None:
        tc = compute_change(trend["traffic_baseline"], trend["traffic_final"])
        tb_k = f"{tc.baseline / 1000:.1f}K"
        tf_k = f"{tc.final / 1000:.1f}K"
        sign = "+" if (tc.diff or 0) >= 0 else "−"
        direction = "up" if (tc.pct_change or 0) >= 0 else "down"
        delta_txt = f"{tc.symbol} {sign}{int(round(abs(tc.diff or 0))):,} ({format_signed_pct(tc.pct_change, 1)})"
        add("4.1K", tf_k, ["p2", "p3", "p4"])
        add("Baseline 3.4K", f"Baseline {tb_k}", ["p2"])
        add("3.4K", tb_k, ["p3", "p4"])
        add("▲ +700 (+21%)", delta_txt, ["p2", "p3", "p4"])
        add("up 21%", f"{direction} {abs(tc.pct_change or 0):.1f}%", ["p2", "p3"])
        add("Sep 2025", base_lbl, ["p3", "p4"])
        add("Sep 2026", final_lbl, ["p3", "p4"])
    add("Mobile estimated organic traffic is up 13% since project start", "Mobile-only trend: NOT AVAILABLE (uploaded export is worldwide/desktop overview)", ["p4"])
    add("and AI visibility up 16 pts since project start", f"and AI visibility {ai_pdf['ai_visibility']}% (snapshot)" if ai_pdf.get("ai_visibility") is not None else "and AI visibility N/A (not exported)", ["p2"])

    # Keywords & buckets (p2, p5 — strictly scoped to prevent "96" hitting "2,696"!)
    if pos:
        fb, pb = pos["final_buckets"], pos["prev_buckets"]
        kc = compute_change(pos["organic_total_prev"], pos["organic_total_final"])
        t10c = compute_change(pos["top10_prev"], pos["top10_final"])
        kw_sign = "+" if (kc.diff or 0) >= 0 else ""
        t10_sign = "+" if (t10c.diff or 0) >= 0 else ""
        add("1,436", f"{pos['organic_total_final']:,}", ["p2", "p5"])
        add("1,184", f"{pos['organic_total_prev']:,}", ["p2", "p5"])
        add("+252", f"{kw_sign}{int(kc.diff)}", ["p2", "p5"])
        add("▲ +252 (+21%)", f"{kc.symbol} {kw_sign}{int(kc.diff)} ({format_signed_pct(kc.pct_change, 1)})", ["p2"])
        add("▲ +21%", f"{kc.symbol} {format_signed_pct(kc.pct_change, 1)}", ["p5"])
        add("299", f"{pos['top10_final']:,}", ["p2"])
        add("238", f"{pos['top10_prev']:,}", ["p2"])
        add("▲ +61 (+26%)", f"{t10c.symbol} {t10_sign}{int(t10c.diff)} ({format_signed_pct(t10c.pct_change, 1)})", ["p2"])
        add("118 + 181 + 196 + 941 = 1,436", f"{fb['1_3']} + {fb['4_10']} + {fb['11_20']} + {fb['21_100']} = {pos['organic_total_final']:,}", ["p5"])

        # Real bucket deltas on p5 (never leave +23% / +27% / +4% / +24%!)
        for old_badge, key in [
            ("▲ +23%", "1_3"),
            ("▲ +27%", "4_10"),
            ("● +4%", "11_20"),
            ("▲ +24%", "21_100"),
        ]:
            bc = compute_change(pb[key], fb[key])
            add(old_badge, f"{bc.symbol} {format_signed_pct(bc.pct_change, 1)}", ["p5"])

        # Scoped bucket counts ONLY on p5
        add("118", str(fb["1_3"]), ["p5"])
        add("Baseline 96", f"Baseline {pb['1_3']}", ["p5"])
        add("181", str(fb["4_10"]), ["p5"])
        add("Baseline 142", f"Baseline {pb['4_10']}", ["p5"])
        add("196", str(fb["11_20"]), ["p5"])
        add("Baseline 188", f"Baseline {pb['11_20']}", ["p5"])
        add("941", str(fb["21_100"]), ["p5"])
        add("Baseline 758", f"Baseline {pb['21_100']}", ["p5"])

        # Slide 6 tracked keywords header & dummy rows
        add("6 of our 10 selected keywords now rank in Google’s top 10.", f"Top 10 US organic keywords by volume (single SEMrush export: {pos['organic_total_final']:,} keywords).", ["p6"])
        add("4 of them didn’t rank at all when we started.", "Historical Q1–Q3 columns are marked – (not in single export).", ["p6"])
        dummy_p6 = [
            "fort worth hotels",
            "hotels in downtown fort worth",
            "hotels near convention center",
            "downtown fort worth hotels",
            "fort worth hotels with pool",
            "hotels near dickies arena",
            "fort worth event venues",
            "sundance square hotels",
            "hotels near will rogers center",
            "fort worth wedding venues",
        ]
        for old_kw, item in zip(dummy_p6, pos.get("top_10_keywords", [])):
            add(old_kw, item["keyword"], ["p6"])

    # Slide 7 related Fort Worth keywords — never leak Fort Worth into another client!
    add("We also helped " + client + " rank for 18 related high-intent keywords.  7 of them on page 1.", "Additional tracked keyword expansion: NOT AVAILABLE (requires Position Tracking export).", ["p7"])
    add("We also helped Sheraton Fort Worth Downtown rank for 18 related high-intent keywords.  7 of them on page 1.", "Additional tracked keyword expansion: NOT AVAILABLE (requires Position Tracking export).", ["p7"])
    add("The biggest gains were in meetings & events searches, e.g. “fort worth meeting space” from 52 to 9.", "Upload a multi-period Position Tracking export to populate additional related keywords.", ["p7"])
    for old_p7 in [
        "fort worth stockyards hotels",
        "hotels near tcu",
        "hotels near will rogers memorial center",
        "hotels near bass performance hall",
        "hotels near fort worth water gardens",
        "fort worth meeting space",
        "fort worth event space",
        "fort worth business hotel",
        "conference hotel fort worth",
        "fort worth hotel ballroom",
    ]:
        add(old_p7, "— (not provided)", ["p7"])

    # Slide 8 Backlinks & Link Authority (strictly scoped)
    if bl:
        add("241", f"{bl['ref_domains']:,}", ["p2", "p8"])
        add("Baseline 186", "Snapshot export", ["p2"])
        add("Start of Project: 186 (spam excluded)", f"Export: {bl['ref_domains']:,} domains", ["p8"])
        add("SEMrush, 1Y view · Baseline (Oct 2025): 186", f"SEMrush Backlinks export · {bl['ref_domains']:,} referring domains", ["p8"])
        add("▲ +55 (+30%)", "● Snapshot", ["p2", "p8"])
        add("+55 since project start", "Snapshot export (no baseline provided)", ["p8"])
        add("4.4K", f"{bl['backlinks'] / 1000:.1f}K", ["p2", "p8", "p9"])
        add("Backlinks 4.4K · ▼ −8%", f"Backlinks {bl['backlinks'] / 1000:.1f}K · Snapshot", ["p2"])
        add("Backlinks 4.8K → 4.4K (−8%)", "See organic trend slide", ["p2"])
        add("▼ −400 (−8%)", "● Snapshot", ["p8"])
        add("Start of Project:  4.8K · text 4.0K · image 410", f"Total backlinks: {bl['backlinks']:,} (snapshot)", ["p8"])
    if ai_pdf.get("authority_score") is not None:
        add("92 / 100", f"{ai_pdf['authority_score']} / 100", ["p8"])
        add("Start of Project:  92 · benchmark 80+ (above)", f"SEMrush rating: {ai_pdf.get('authority_label', 'Snapshot')}", ["p8"])
    else:
        add("92 / 100", "N/A", ["p8"])
        add("Start of Project:  92 · benchmark 80+ (above)", "Not provided in exports", ["p8"])
    add("● 0 pts", "● Snapshot", ["p8"])
    add("Relevant share: 49%. Not measured at baseline.", "Link quality breakdown: NOT AVAILABLE (not exported).", ["p8"])
    add("49%", "–", ["p8"])
    add("43%", "–", ["p8"])
    add("8%", "–", ["p8"])
    add("38 of 58", "–", ["p8"])
    add("15 of 58", "–", ["p8"])
    add("5 of 58", "–", ["p8"])
    add("0 of 58", "–", ["p8"])
    add("58", "N/A", ["p8"])
    add("Disavowed 9 spam domains.", "Outreach log: NOT AVAILABLE (add ClickUp/outreach export).", ["p8"])

    # Scoped p10 AI Visibility (prefer real Visibility Suite .mhtml when provided!)
    ai_vis = vs.get("visibility_pct") if vs else ai_pdf.get("ai_visibility")
    if vs:
        v_pct = f"{vs['visibility_pct']:.1f}%"
        v_base = f"{vs['visibility_baseline_pct']:.1f}%" if vs.get("visibility_baseline_pct") is not None else "N/A"
        v_delta = f"{'▲' if vs['visibility_delta_pts'] > 2 else ('▼' if vs['visibility_delta_pts'] < -2 else '●')} {vs['visibility_delta_pts']:+.2f} pts"
        add("34%", v_pct, ["p2", "p9", "p10", "p11"])
        add("Baseline 18%", f"Baseline {v_base}", ["p2", "p10"])
        add("▲ +16 pts", v_delta, ["p2", "p10"])
        add("+16 pts since project start.", f"{vs['visibility_delta_pts']:+.2f} pts ({vs.get('date_range', 'Visibility Suite')}).", ["p10"])
        add("and AI visibility up 16 pts since project start", f"and AI visibility {vs['visibility_delta_pts']:+.2f} pts to {v_pct}", ["p2"])
        add("Meets 30% visibility target", f"{'Meets' if vs['visibility_pct'] >= 30 else 'Below'} 30% visibility target", ["p10"])
        add("Gemini visibility 29% vs 30% target", f"AI visibility {v_pct} (#{vs.get('visibility_rank', 1)} of {vs.get('comp_count', 4)})", ["p2"])
        if vs.get("sov_rank"):
            add("1st of 4", f"#{vs['sov_rank']} of {vs.get('comp_count', 4)}", ["p2", "p9", "p12"])
            add("Baseline 3rd of 4", f"SOV {vs.get('sov_pct', 0):.2f}% ({vs.get('sov_delta_pts', 0):+.2f} pts)", ["p2"])
            add("▲ +2 places", f"● {vs.get('sov_delta_pts', 0):+.2f} pts", ["p2"])
        if vs.get("reputation_score") is not None:
            add("Above Average · 71", f"Reputation {vs['reputation_score']:.2f} ({vs.get('reputation_vs_comp', 0):+.2f} vs comp)", ["p10"])
            add("Baseline Average ·  50", f"Rec rate: {vs.get('rec_pct', 0):.2f}%", ["p10"])
        if vs.get("mentions") is not None:
            add("77", str(vs["mentions"]), ["p10"])
            add("Project Start  41", f"Citation share {vs.get('citation_share_pct', 0):.2f}%", ["p10"])
        comps = vs.get("competitors") or []
        if comps:
            other_comps = [c for c in comps if not c.get("is_you")]
            for old_c, real_c in zip(["Omni Fort Worth Hotel", "Worthington Renaissance", "Hilton Fort Worth"], other_comps):
                add(old_c, real_c["brand"], ["p9", "p12"])
            add("has 31.4% of AI share of voice, 1st of 4.  +8.6 pts since project start.", f"has {vs.get('sov_pct', 0):.2f}% of AI share of voice (#{vs.get('sov_rank', 1)} of {len(comps)}), {vs.get('sov_delta_pts', 0):+.2f} pts.", ["p12"])
            add("Baseline rank: 3rd of 4.", f"Date range: {vs.get('date_range', '')} · {vs.get('prompts_count', 50)} prompts.", ["p12"])
    elif ai_vis is not None:
        add("34%", f"{ai_vis}%", ["p2", "p9", "p10", "p11"])
        add("Baseline 18%", f"{ai_pdf.get('ai_mentions', 'N/A')} mentions · {ai_pdf.get('ai_cited_pages', 'N/A')} cited", ["p2", "p10"])
        add("▲ +16 pts", "● Snapshot", ["p2", "p10"])
        add("+16 pts since project start.", f"Snapshot: {ai_pdf.get('ai_mentions', 'N/A')} mentions · {ai_pdf.get('ai_cited_pages', 'N/A')} cited pages.", ["p10"])
        add("Meets 30% visibility target", f"{'Meets' if ai_vis >= 30 else 'Below'} 30% visibility target", ["p10"])
        add("Gemini visibility 29% vs 30% target", f"AI visibility {ai_vis}% vs 30% target", ["p2"])
    if not vs:
        add("Above Average · 71", "Not available (no Sentiment export)", ["p10"])
        add("Baseline Average ·  50", "Snapshot only", ["p10"])
        if ai_pdf.get("ai_mentions") is not None:
            add("Project Start  41", "Snapshot total mentions", ["p10"])
            add("▲ +36", "● Snapshot", ["p10"])
        if ai_pdf.get("ai_cited_pages") is not None:
            add("Project Start 0", "Snapshot cited pages", ["p10"])
            add("▲ +3", "● Snapshot", ["p10"])
    add("41%", "–", ["p10"])
    add("22%", "–", ["p10"])
    add("+19 pts", "–", ["p10"])
    add("15%", "–", ["p10"])
    add("29%", "–", ["p10"])
    add("+14 pts", "–", ["p10"])
    add("19%", "–", ["p10"])
    add("36%", "–", ["p10"])
    add("+17 pts", "–", ["p10"])
    add("16%", "–", ["p10"])
    add("30%", "–", ["p10"])

    # Scoped p9 comp set & p12 SoV (never leave dummy 31.4% / 22.8% / 8.9K!)
    if not (vs and vs.get("competitors")):
        add("Highest in the comp set on: AI visibility (34%), AI share of voice (31.4%) and brand mentions (77).", "Comp set AI benchmark: NOT AVAILABLE (no competitor Visibility Suite export provided).", ["p9"])
        add("Below the leader on: total backlinks (4.4K vs Worthington Renaissance 9K).", "Upload competitor exports to populate comp set backlink ranking.", ["p9"])
        add("has 31.4% of AI share of voice, 1st of 4.  +8.6 pts since project start.", "AI share of voice: NOT AVAILABLE (no competitor Visibility Suite export provided).", ["p12"])
        for old_val in ["31.4%", "22.8%", "+8.6 pts", "33.1%", "29.7%", "−3.4 pts", "25.4%", "21.6%", "−3.8 pts", "18.7%", "17.3%", "−1.4 pts"]:
            add(old_val, "–", ["p9", "p12"])
        for old_val in ["31%", "24%", "19%", "8.9K", "304", "4.8K", "−8%"]:
            add(old_val, "–", ["p9"])
        add("Baseline rank: 3rd of 4.", "No comp set export provided.", ["p12"])

    # Scoped p11 AI Topics (not in Domain Overview PDF)
    add("is strongest in Meetings & events (46%) and weakest in Deals (13%)", "AI visibility by topic: NOT AVAILABLE (upload Visibility Suite prompt sheet).", ["p11"])
    for old_pct in ["43%", "31%", "25%", "46%", "28%", "17%", "13%", "41%", "38%", "40%"]:
        add(old_pct, "–", ["p11"])

    # Scoped p13 Work Completed (safe multi-char phrases only; single digits handled by exact cell reset)
    add("199 optimizations delivered over 12 months", "Work completed log: NOT AVAILABLE (add ClickUp/quarterly report export)", ["p13"])
    add("199", "N/A", ["p13"])

    # Scoped p16 Appendix A2 indexed pages & site health
    if sf:
        add("64", f"{sf['indexable_html']} (indexable HTML)", ["p16"])
    else:
        add("64", "N/A (no crawl CSV)", ["p16"])
    if audit.get("site_health_pct") is not None:
        add("71", f"{audit['site_health_pct']}% site health", ["p16"])
    else:
        add("71", "N/A", ["p16"])

    # Ensure longest strings run first within the same scope
    ops.sort(key=lambda item: (len(item.get("pages") or []) > 0, -len(item["find"])))
    return ops


def build_exact_replacements(
    *,
    client: str,
    domain: str,
    brand: str,
    trend: Dict[str, Any],
    pos: Dict[str, Any],
    bl: Dict[str, Any],
    gsc: Dict[str, Any],
    sf: Dict[str, Any],
    audit: Dict[str, Any],
    ai_pdf: Dict[str, Any],
) -> Dict[str, str]:
    """Build verified, ordered replacements for the 15-slide Cogwheel Final deck."""
    r: Dict[str, str] = {
        "EXAMPLE · DUMMY DATA · OLD BASELINE": "FINAL REPORT",
        "EXAMPLE · DUMMY DATA": "FINAL REPORT",
        " · DUMMY DATA": "",
        "BRAND.COM · SHERATON (MARRIOTT)": f"VANITY.COM · {brand}",
        "SHERATON FORT WORTH DOWNTOWN HOTEL": client,
        "Sheraton Fort Worth Downtown": client,
        "marriott.com · Sheraton Fort Worth Downtown Hotel pages": f"{domain} · Vanity Domain",
        "marriott.com hotel pages · Brand.com": f"{domain} · Vanity Domain",
        "Marriott brand reporting": "Not provided (GSC/SEMrush only)",
        "$39.6K": "N/A",
        "Baseline $38.1K": "Not provided",
        "● +$1.5K (+4%)": "● NOT AVAILABLE",
        "Omni Fort Worth Hotel": "Comp set N/A (not exported)",
        "Worthington Renaissance": "Comp set N/A (not exported)",
        "Hilton Fort Worth": "Comp set N/A (not exported)",
        "Omni, Worthington, Hilton": "Comp set not provided",
        "1st of 4": "N/A",
        "Baseline 3rd of 4": "No comp set exported",
        "▲ +2 places": "● NOT AVAILABLE",
        "Comp set est. organic traffic: −4% over the same period (slide 3).": (
            "Comp set organic trend: NOT AVAILABLE (no competitor exports provided)."
        ),
        "[insert of VERY short analysis of what the gains (or losses) means to the hotel for visibility and what needs to be done to keep them.]": (
            f"Summary derived from verified {domain} exports. Replace with channel commentary before final delivery."
        ),
    }

    if trend.get("traffic_baseline") is not None and trend.get("traffic_final") is not None:
        tc = compute_change(trend["traffic_baseline"], trend["traffic_final"])
        tb_k = f"{tc.baseline / 1000:.1f}K"
        tf_k = f"{tc.final / 1000:.1f}K"
        sign = "+" if (tc.diff or 0) >= 0 else "−"
        r["4.1K"] = tf_k
        r["Baseline 3.4K"] = f"Baseline {tb_k}"
        r["3.4K"] = tb_k
        r["▲ +700 (+21%)"] = f"{tc.symbol} {sign}{int(round(abs(tc.diff or 0))):,} ({format_signed_pct(tc.pct_change, 1)})"
        r["up 21%"] = f"{'up' if (tc.pct_change or 0) >= 0 else 'down'} {abs(tc.pct_change or 0):.1f}%"

    if pos:
        fb, pb = pos["final_buckets"], pos["prev_buckets"]
        kc = compute_change(pos["organic_total_prev"], pos["organic_total_final"])
        t10c = compute_change(pos["top10_prev"], pos["top10_final"])
        r["1,436"] = f"{pos['organic_total_final']:,}"
        r["1,184"] = f"{pos['organic_total_prev']:,}"
        r["+252"] = f"+{int(kc.diff)}" if (kc.diff or 0) >= 0 else f"{int(kc.diff)}"
        r["▲ +21%"] = f"{kc.symbol} {format_signed_pct(kc.pct_change, 1)}"
        r["299"] = f"{pos['top10_final']:,}"
        r["238"] = f"{pos['top10_prev']:,}"
        r["▲ +61 (+26%)"] = f"{t10c.symbol} {'+' if (t10c.diff or 0) >= 0 else ''}{int(t10c.diff)} ({format_signed_pct(t10c.pct_change, 1)})"
        r["118 + 181 + 196 + 941 = 1,436"] = f"{fb['1_3']} + {fb['4_10']} + {fb['11_20']} + {fb['21_100']} = {pos['organic_total_final']:,}"
        r["118"], r["96"] = str(fb["1_3"]), str(pb["1_3"])
        r["181"], r["142"] = str(fb["4_10"]), str(pb["4_10"])
        r["196"], r["188"] = str(fb["11_20"]), str(pb["11_20"])
        r["941"], r["758"] = str(fb["21_100"]), str(pb["21_100"])

        dummy_kws = [
            "fort worth hotels with pool",
            "hotels in downtown fort worth",
            "downtown fort worth hotels",
            "hotels near convention center",
            "hotels near dickies arena",
            "hotels near will rogers center",
            "sundance square hotels",
            "fort worth event venues",
            "fort worth wedding venues",
            "fort worth hotels",
        ]
        for old_kw, new_item in zip(dummy_kws, pos.get("top_10_keywords", [])):
            r[old_kw] = new_item["keyword"]

    if bl:
        r["241"] = f"{bl['ref_domains']:,}"
        r["Baseline 186"] = "Snapshot export"
        r["Start of Project: 186 (spam excluded)"] = f"Export: {bl['ref_domains']:,} domains"
        r["▲ +55 (+30%)"] = "● Snapshot"
        r["4.4K"] = f"{bl['backlinks'] / 1000:.1f}K"
        r["Backlinks 4.4K · ▼ −8%"] = f"Backlinks {bl['backlinks'] / 1000:.1f}K · Snapshot"
        r["Backlinks 4.8K → 4.4K (−8%)"] = "See organic trend slide"

    if ai_pdf.get("ai_visibility") is not None:
        r["34%"] = f"{ai_pdf['ai_visibility']}%"
        r["Baseline 18%"] = f"{ai_pdf.get('ai_mentions', 'N/A')} mentions · {ai_pdf.get('ai_cited_pages', 'N/A')} cited"
        r["▲ +16 pts"] = "● Snapshot"
        r["Gemini visibility 29% vs 30% target"] = f"AI visibility {ai_pdf['ai_visibility']}% vs 30% target"

    gains = []
    if gsc:
        gc = compute_change(gsc["baseline_clicks"], gsc["final_clicks"])
        gains.append(f"GSC clicks {format_signed_pct(gc.pct_change, 1)} ({gsc['baseline_clicks']} → {gsc['final_clicks']})")
    if audit.get("site_health_pct") is not None:
        gains.append(f"Site Health {audit['site_health_pct']}% ({audit.get('broken', 0)} broken)")
    if gains:
        r["Referring domains 186 → 241 (+30%) · Tracked keywords in top 10: 3 → 6"] = " · ".join(gains)

    if sf:
        r["64"] = f"{sf['indexable_html']} (indexable HTML)"
    if audit.get("site_health_pct") is not None:
        r["71"] = f"{audit['site_health_pct']}% site health"

    return r


def main() -> int:
    parser = argparse.ArgumentParser(description="Auto-extract client SEO files and populate a Google Slides copy.")
    parser.add_argument("--client", required=True, help="Client / Hotel display name.")
    parser.add_argument("--domain", required=True, help="Client website domain (e.g. hotellajolla.com).")
    parser.add_argument("--brand", default="INDEPENDENT", help="Brand line for Slide 1.")
    parser.add_argument("--data-dir", default=str(Path.home() / "Downloads"), help="Folder containing exported SEO files.")
    parser.add_argument("--target-url", required=True, help="URL or ID of the copied Google Slides template.")
    parser.add_argument("--save-json", help="Optional path to save the extracted client JSON report.")
    parser.add_argument("--dry-run", action="store_true", help="Extract & preview without modifying Google Slides.")
    args = parser.parse_args()

    folder = Path(args.data_dir).expanduser()
    slug = args.domain.split(".")[0].lower()

    trend_file = _find_latest(folder, [f"*{slug}*overview-trend*.xlsx", "overview-trend*.xlsx"])
    pos_file = _find_latest(folder, [f"*{slug}*organic.Positions*.xlsx", "*organic.Positions*.xlsx"])
    bl_file = _find_latest(folder, [f"*{slug}*backlinks_refdomains*.xlsx", "*backlinks_refdomains*.xlsx"])
    gsc_file = _find_latest(folder, [f"*{slug}*Performance-on-Search*.xlsx", "*Performance-on-Search*.xlsx"])
    sf_file = _find_latest(folder, ["internal_all*.csv", "intsernal_all*.csv"])
    ai_file = _find_latest(folder, [f"*{slug}*Domain Overview*.pdf", "*Domain Overview*.pdf"])
    audit_file = _find_latest(folder, [f"*{slug}*Site Audit*.pdf", "*Site Audit*.pdf"])
    vs_file = _find_latest(folder, ["*visibilitysuite*.mhtml", "*visibility*.mhtml"])

    trend = extract_overview_trend(trend_file) if trend_file else {}
    pos = extract_organic_positions(pos_file) if pos_file else {}
    bl = extract_backlinks(bl_file) if bl_file else {}
    gsc = extract_gsc_clicks(gsc_file) if gsc_file else {}
    sf = extract_screaming_frog(sf_file) if sf_file else {}
    ai_pdf = extract_domain_overview_pdf(ai_file) if ai_file else {}
    audit = extract_site_audit_pdf(audit_file) if audit_file else {}
    vs_mhtml = extract_visibility_suite_mhtml(vs_file) if vs_file else {}

    summary = {
        "client": args.client,
        "domain": args.domain,
        "sources": {
            "trend": trend,
            "positions": pos,
            "backlinks": bl,
            "gsc": gsc,
            "screaming_frog": sf,
            "ai_overview_pdf": ai_pdf,
            "site_audit_pdf": audit,
            "visibility_suite": vs_mhtml,
        },
    }
    if args.save_json:
        Path(args.save_json).write_text(json.dumps(summary, indent=2), encoding="utf-8")

    replacements = build_exact_replacements(
        client=args.client,
        domain=args.domain,
        brand=args.brand,
        trend=trend,
        pos=pos,
        bl=bl,
        gsc=gsc,
        sf=sf,
        audit=audit,
        ai_pdf=ai_pdf,
    )
    ops = [
        {"op": "replace-all-text", "contains": k, "replace_text": v}
        for k, v in sorted(replacements.items(), key=lambda kv: len(kv[0]), reverse=True)
        if k != v
    ]

    if args.dry_run:
        print(f"[DRY RUN] Client={args.client} | Domain={args.domain} | Ops={len(ops)}")
        print(json.dumps(summary["sources"], indent=2))
        return 0

    m = re.search(r"/presentation/d/([a-zA-Z0-9_-]+)", args.target_url)
    target_id = m.group(1) if m else args.target_url.strip()

    try:
        subprocess.run(["gslides", "mutate", "delete-slide", target_id, "ob_rules"], check=True, capture_output=True)
    except subprocess.CalledProcessError:
        pass  # ob_rules already deleted

    import tempfile

    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as tmp:
        json.dump(ops, tmp, ensure_ascii=False, indent=2)
        tmp_path = tmp.name
    try:
        subprocess.run(["gslides", "mutate", "batch", target_id, "-f", tmp_path], check=True)
    finally:
        Path(tmp_path).unlink(missing_ok=True)

    ver = verify_presentation(target_id)
    print(f"VERIFIED: Slides={ver['slides_inspected']} | Critical={ver['critical_issues']} | Total={ver['total_issues']}")
    print(f"URL: https://docs.google.com/presentation/d/{target_id}/edit")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
