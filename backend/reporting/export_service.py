"""Report export service for JSON, HTML preview, and CSV summary tables (v4.4.0)."""

from __future__ import annotations

import csv
import html
import io
import json
from typing import Any, Dict


def export_report_json(report: Dict[str, Any]) -> str:
    return json.dumps(report, indent=2, ensure_ascii=False)


def export_report_csv(report: Dict[str, Any]) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["metric", "baseline", "final", "diff", "pct_change", "status"])
    metrics = report.get("metrics") if isinstance(report.get("metrics"), dict) else {}
    for key, val in metrics.items():
        if isinstance(val, dict):
            writer.writerow(
                [
                    key,
                    val.get("baseline", ""),
                    val.get("final", ""),
                    val.get("diff", ""),
                    val.get("pct_change", ""),
                    val.get("status", ""),
                ]
            )
        else:
            writer.writerow([key, "", val, "", "", "OK"])
    return buf.getvalue()


def export_report_html(report: Dict[str, Any]) -> str:
    meta = report.get("report_metadata") if isinstance(report.get("report_metadata"), dict) else {}
    summary = report.get("executive_summary") if isinstance(report.get("executive_summary"), dict) else {}
    client = html.escape(str(meta.get("client_name") or "Client"))
    period = html.escape(str(meta.get("reporting_period") or ""))
    headline = html.escape(str(summary.get("headline") or ""))
    return (
        f"<!doctype html><html><head><meta charset='utf-8'><title>{client} SEO Report</title></head>"
        f"<body><h1>{client}</h1><p>{period}</p><p><strong>{headline}</strong></p></body></html>"
    )
