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

    out: Dict[str, Any] = {
        "source": xlsx_path.name,
        "baseline_month": base_month,
        "final_month": final_month,
    }
    for r in rows[1:]:
        metric = str(r[2] or "").strip().lower()
        if metric == "organic traffic":
            out["traffic_baseline"] = r[base_idx]
            out["traffic_final"] = r[final_idx]
        elif metric == "organic keywords":
            out["keywords_baseline"] = r[base_idx]
            out["keywords_final"] = r[final_idx]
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
    import openpyxl

    wb = openpyxl.load_workbook(xlsx_path, read_only=True, data_only=True)
    try:
        ws = wb[wb.sheetnames[0]]
        rows = list(ws.iter_rows(values_only=True))
    finally:
        wb.close()

    if len(rows) <= 1:
        return {}
    ref_domains = len(rows) - 1
    backlinks = sum(
        int(r[2]) for r in rows[1:] if len(r) > 2 and r[2] is not None and str(r[2]).isdigit()
    )
    return {"source": xlsx_path.name, "ref_domains": ref_domains, "backlinks": backlinks}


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

    # Best-effort extraction of Site/AI labels without guessing absent values
    out: Dict[str, Any] = {"source": pdf_path.name}
    nums = [line.strip() for line in text.splitlines() if line.strip()]
    for i, line in enumerate(nums):
        if line == "US" and i + 2 < len(nums):
            pass
    m_ai = re.search(r"AI Search\s+AI Visibility\s+Mentions\s+Cited Pages.*?\n(\d+)\n(\d+)\n(\d+)", text, re.S)
    if m_ai:
        out["ai_visibility"] = int(m_ai.group(1))
        out["ai_mentions"] = int(m_ai.group(2))
        out["ai_cited_pages"] = int(m_ai.group(3))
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
    sf_file = _find_latest(folder, ["internal_all.csv"])
    ai_file = _find_latest(folder, [f"*{slug}*Domain Overview*.pdf", "*Domain Overview*.pdf"])
    audit_file = _find_latest(folder, [f"*{slug}*Site Audit*.pdf", "*Site Audit*.pdf"])

    trend = extract_overview_trend(trend_file) if trend_file else {}
    pos = extract_organic_positions(pos_file) if pos_file else {}
    bl = extract_backlinks(bl_file) if bl_file else {}
    gsc = extract_gsc_clicks(gsc_file) if gsc_file else {}
    sf = extract_screaming_frog(sf_file) if sf_file else {}
    ai_pdf = extract_domain_overview_pdf(ai_file) if ai_file else {}
    audit = extract_site_audit_pdf(audit_file) if audit_file else {}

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
