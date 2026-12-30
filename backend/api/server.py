"""Zero-dependency HTTP API server connecting the SaaS UI to the Python backend.

Run locally:
  python3 -m backend.api.server --port 8000
"""

from __future__ import annotations

import argparse
import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any, Dict, List, Tuple

from backend.clients.service import ClientService
from backend.core.config import AppConfig
from backend.ingestion.file_requirements import export_requirements
from backend.integrations.google_slides_adapter import (
    apply_replacements_live,
    apply_replacements_with_oauth_token,
    build_batch_update_requests,
    get_oauth_client_id,
    is_configured as gslides_is_configured,
)
from backend.metrics.metric_dictionary import export_dictionary
from backend.orchestration.job_manager import JobManager
from backend.orchestration.pipeline import run_backend_pipeline
from backend.reporting.export_service import export_report_csv, export_report_html, export_report_json
from backend.reporting.report_blueprint import export_blueprint
from backend.reporting.report_builder import build_report_ready_json
from backend.reporting.template_intelligence import list_templates
from backend.storage.sqlite_repository import SQLiteReportRepository
from data_validator import validate_report_data

CONFIG = AppConfig()
JOB_MANAGER = JobManager()
CLIENT_REPO = SQLiteReportRepository(os.getenv("SQLITE_DB_PATH", ":memory:"))
CLIENT_SERVICE = ClientService(CLIENT_REPO)
REPORT_HISTORY: List[Dict[str, Any]] = []
REPORT_STORE: Dict[str, Dict[str, Any]] = {}

DEFAULT_ALLOWED_ORIGINS = [
    "https://gslides-seo-report-automator.vercel.app",
    "http://localhost:8000",
    "http://127.0.0.1:8000",
    "http://localhost:3000",
]


def get_allowed_origins() -> List[str]:
    raw = os.getenv("ALLOWED_ORIGINS", "").strip()
    if not raw:
        return list(DEFAULT_ALLOWED_ORIGINS)
    return [o.strip() for o in raw.split(",") if o.strip()]


def _extract_single_file(safe_name: str, fp: Any, abr: Any) -> Tuple[str | None, Dict[str, Any]]:
    lower = safe_name.lower()
    if "overview-trend" in lower and lower.endswith(".xlsx"):
        return "trend", abr.extract_overview_trend(fp)
    if "organic.positions" in lower and lower.endswith(".xlsx"):
        return "pos", abr.extract_organic_positions(fp)
    if "backlinks_refdomains" in lower and lower.endswith(".xlsx"):
        return "bl", abr.extract_backlinks(fp)
    if "performance-on-search" in lower and lower.endswith(".xlsx"):
        return "gsc", abr.extract_gsc_clicks(fp)
    if lower.endswith(".csv") and ("internal_all" in lower or "intsernal_all" in lower):
        return "sf", abr.extract_screaming_frog(fp)
    if "domain overview" in lower and lower.endswith(".pdf"):
        return "ai_pdf", abr.extract_domain_overview_pdf(fp)
    if "site audit" in lower and lower.endswith(".pdf"):
        return "audit", abr.extract_site_audit_pdf(fp)
    if lower.endswith((".mhtml", ".mht", ".html")):
        return "vs_mhtml", abr.extract_visibility_suite_mhtml(fp)
    return None, {}


def handle_api_request(
    method: str,
    path: str,
    body: Dict[str, Any] | None = None,
) -> Tuple[int, Dict[str, Any]]:
    """Pure request router (easy to unit test without opening a socket)."""
    if method == "GET" and path == "/api/health":
        oauth_client_id = get_oauth_client_id()
        return 200, {
            "status": "ok",
            "version": "5.15.0",
            "env": CONFIG.env,
            "gslides_configured": gslides_is_configured(),
            "oauth_configured": bool(oauth_client_id),
            "google_oauth_client_id": oauth_client_id,
        }

    if method == "GET" and path == "/api/reporting-rules":
        from backend.analytics.reporting_rules import REPORTING_RULES

        return 200, REPORTING_RULES

    if method == "POST" and path == "/api/export-pptx":
        import base64
        from backend.reporting.pptx_exporter import build_pptx_bytes

        payload = body if isinstance(body, dict) else {}
        client = str(payload.get("client") or "Client Hotel").strip()
        domain = str(payload.get("domain") or "").strip()
        brand = str(payload.get("brand") or "").strip()
        extracted = payload.get("extracted") if isinstance(payload.get("extracted"), dict) else {}
        try:
            raw_pptx, slides_count, filename = build_pptx_bytes(
                client=client,
                domain=domain,
                brand=brand,
                extracted=extracted,
            )
        except Exception as exc:
            return 500, {"error": f"Failed to build PPTX: {exc}"}
        return 200, {
            "ok": True,
            "filename": filename,
            "slides_count": slides_count,
            "content_type": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
            "content_b64": base64.b64encode(raw_pptx).decode("ascii"),
        }

    if method == "POST" and path == "/api/export-sheet":
        import base64
        from backend.reporting.sheet_exporter import build_analysis_sheet_bytes

        payload = body if isinstance(body, dict) else {}
        client = str(payload.get("client") or "Client Hotel").strip()
        domain = str(payload.get("domain") or "").strip()
        brand = str(payload.get("brand") or "").strip()
        extracted = payload.get("extracted") if isinstance(payload.get("extracted"), dict) else {}
        try:
            raw_xlsx, filename = build_analysis_sheet_bytes(
                client=client,
                domain=domain,
                brand=brand,
                extracted=extracted,
            )
        except Exception as exc:
            return 500, {"error": f"Failed to build Analysis Sheet: {exc}"}
        return 200, {
            "ok": True,
            "filename": filename,
            "content_type": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            "content_b64": base64.b64encode(raw_xlsx).decode("ascii"),
        }

    if method == "POST" and path == "/api/audit-calculations":
        from backend.analytics.report_calculator import audit_deck_calculations

        payload = body if isinstance(body, dict) else {}
        deck_text = str(payload.get("deck_text") or "")
        if not deck_text.strip():
            return 400, {"error": "Missing required field: deck_text"}
        return 200, audit_deck_calculations(deck_text)

    if method == "POST" and path == "/api/extract-file":
        import base64, tempfile
        from pathlib import Path as _Path
        import auto_build_report as abr

        payload = body if isinstance(body, dict) else {}
        name = str(payload.get("name") or "").strip()
        content_b64 = str(payload.get("content_b64") or "").strip()
        if not name or not content_b64:
            return 400, {"error": "Missing required fields: name, content_b64"}
        safe_name = _Path(name).name
        try:
            raw = base64.b64decode(content_b64)
        except Exception:
            return 400, {"error": f"Invalid base64 payload for {safe_name}"}
        with tempfile.TemporaryDirectory() as td:
            fp = _Path(td) / safe_name
            fp.write_bytes(raw)
            try:
                slot, data = _extract_single_file(safe_name, fp, abr)
            except Exception as exc:
                return 422, {"error": f"Failed to parse {safe_name}: {exc}"}
        return 200, {"ok": True, "name": safe_name, "slot": slot, "data": data}

    if method == "POST" and path == "/api/generate-slides":
        payload = body if isinstance(body, dict) else {}
        target_url = str(payload.get("target_url") or "").strip()
        if not target_url:
            return 400, {"error": "Missing required field: target_url"}

        # Accept pre-extracted metrics (keeps payload tiny) and/or base64 files
        import base64, tempfile
        from pathlib import Path as _Path
        import auto_build_report as abr

        extracted_in = payload.get("extracted") if isinstance(payload.get("extracted"), dict) else {}
        slots: Dict[str, Dict[str, Any]] = {
            k: (dict(extracted_in[k]) if isinstance(extracted_in.get(k), dict) else {})
            for k in ("trend", "pos", "bl", "gsc", "sf", "ai_pdf", "audit", "vs_mhtml")
        }

        files_in = payload.get("files") if isinstance(payload.get("files"), list) else []
        client = str(payload.get("client") or "Client Hotel").strip()
        domain = str(payload.get("domain") or "").strip()
        brand = str(payload.get("brand") or "INDEPENDENT").strip()

        if files_in:
            with tempfile.TemporaryDirectory() as td:
                td_path = _Path(td)
                for item in files_in:
                    if not isinstance(item, dict) or not item.get("name") or not item.get("content_b64"):
                        continue
                    safe_name = _Path(str(item["name"])).name
                    raw = base64.b64decode(item["content_b64"])
                    fp = td_path / safe_name
                    fp.write_bytes(raw)
                    slot, data = _extract_single_file(safe_name, fp, abr)
                    if slot and data:
                        slots[slot] = data

        replacements = abr.build_exact_replacements(
            client=client,
            domain=domain,
            brand=brand,
            trend=slots["trend"],
            pos=slots["pos"],
            bl=slots["bl"],
            gsc=slots["gsc"],
            sf=slots["sf"],
            audit=slots["audit"],
            ai_pdf=slots["ai_pdf"],
        )

        oauth_token = str(payload.get("google_access_token") or "").strip()

        scoped_ops = abr.build_scoped_replacements(
            client=client,
            domain=domain,
            brand=brand,
            trend=slots["trend"],
            pos=slots["pos"],
            bl=slots["bl"],
            gsc=slots["gsc"],
            sf=slots["sf"],
            audit=slots["audit"],
            ai_pdf=slots["ai_pdf"],
            vs_mhtml=slots["vs_mhtml"],
        )

        if payload.get("dry_run"):
            return 200, {
                "ok": True,
                "gslides_configured": gslides_is_configured(),
                "oauth_configured": bool(get_oauth_client_id()),
                "error": None,
                "requests_prepared": len(build_batch_update_requests(replacements, delete_ob_rules=False, scoped_ops=scoped_ops)),
                "replacements": replacements,
                "scoped_ops_count": len(scoped_ops),
            }

        if oauth_token:
            try:
                from backend.analytics.reporting_rules import format_deck_title

                res = apply_replacements_with_oauth_token(
                    target_url,
                    replacements,
                    oauth_token,
                    scoped_ops=scoped_ops,
                    deck_title=format_deck_title(client),
                )
                return 200, res
            except PermissionError as exc:
                return 401, {"error": str(exc)}
            except Exception as exc:
                return 500, {"error": str(exc)}

        if not gslides_is_configured():
            return 503, {
                "ok": False,
                "gslides_configured": False,
                "oauth_configured": bool(get_oauth_client_id()),
                "error": "Connect via 'Sign in with Google' (OAuth), configure GOOGLE_SERVICE_ACCOUNT_JSON, or click 'Download .pptx' for instant offline export.",
                "requests_prepared": len(build_batch_update_requests(replacements, delete_ob_rules=False, scoped_ops=scoped_ops)),
                "replacements": replacements,
            }

        try:
            res = apply_replacements_live(target_url, replacements, scoped_ops=scoped_ops)
            return 200, res
        except Exception as exc:
            return 500, {"error": str(exc)}

    if method == "GET" and path == "/api/clients":
        return 200, {"clients": CLIENT_SERVICE.list_clients()}

    if method == "POST" and path == "/api/clients":
        payload = body if isinstance(body, dict) else {}
        try:
            client = CLIENT_SERVICE.create_client(
                str(payload.get("name") or ""),
                str(payload.get("website_url") or ""),
            )
            return 201, {"client": client}
        except ValueError as exc:
            return 400, {"error": str(exc)}

    if method == "GET" and path == "/api/requirements":
        return 200, {"requirements": export_requirements()}

    if method == "GET" and path == "/api/metrics/dictionary":
        return 200, {"metrics": export_dictionary()}

    if method == "GET" and path == "/api/templates":
        return 200, {"templates": list_templates()}

    if method == "POST" and path == "/api/report/export":
        payload = body if isinstance(body, dict) else {}
        fmt = str(payload.get("format") or "json").lower()
        report = payload.get("report") if isinstance(payload.get("report"), dict) else None
        if report is None:
            return 400, {"error": "Missing required object: report"}
        if fmt == "csv":
            return 200, {"format": "csv", "content": export_report_csv(report)}
        if fmt == "html":
            return 200, {"format": "html", "content": export_report_html(report)}
        return 200, {"format": "json", "content": export_report_json(report)}

    if method == "GET" and path == "/api/blueprint":
        return 200, {"slides": export_blueprint()}

    if method == "GET" and path == "/api/history":
        return 200, {"reports": REPORT_HISTORY}

    if method == "GET" and path.startswith("/api/report/"):
        report_id = path.split("/api/report/", 1)[1].strip()
        if report_id not in REPORT_STORE:
            return 404, {"error": f"Report '{report_id}' not found."}
        return 200, REPORT_STORE[report_id]

    if method == "GET" and path.startswith("/api/jobs/"):
        job_id = path.split("/api/jobs/", 1)[1].strip()
        if job_id not in JOB_MANAGER._jobs:
            return 404, {"error": f"Job '{job_id}' not found."}
        return 200, {"job": JOB_MANAGER.to_dict(job_id)}

    if method == "POST" and path == "/api/validate":
        payload = body if isinstance(body, dict) else {}
        return 200, validate_report_data(payload)

    if method == "POST" and path == "/api/report":
        payload = body if isinstance(body, dict) else {}
        pipeline_res = run_backend_pipeline(payload, job_manager=JOB_MANAGER)
        if not pipeline_res["report_ready"]:
            return 422, {
                "error": "Validation failed; critical errors block report generation.",
                "pipeline": pipeline_res,
            }
        report_json = build_report_ready_json(payload)
        job_id = pipeline_res["job"]["job_id"]
        REPORT_STORE[job_id] = {"job": pipeline_res["job"], "report": report_json}
        REPORT_HISTORY.insert(
            0,
            {
                "report_id": job_id,
                "job_id": job_id,
                "client_name": report_json["report_metadata"]["client_name"],
                "reporting_period": report_json["report_metadata"]["reporting_period"],
                "state": pipeline_res["job"]["state"],
                "generated_at": report_json["report_metadata"]["generated_at"],
            },
        )
        return 200, {"report_id": job_id, "job": pipeline_res["job"], "report": report_json}

    return 404, {"error": f"Route not found: {method} {path}"}


class AutomatorRequestHandler(BaseHTTPRequestHandler):
    def _send_json(self, status: int, data: Dict[str, Any]) -> None:
        raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
        origin = (self.headers.get("Origin") or "").strip()
        allowed = get_allowed_origins()

        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        if origin in allowed:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.end_headers()
        self.wfile.write(raw)

    def do_OPTIONS(self) -> None:
        self._send_json(200, {"ok": True})

    def do_GET(self) -> None:
        status, data = handle_api_request("GET", self.path.split("?")[0])
        self._send_json(status, data)

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length") or "0")
        if length > CONFIG.max_upload_bytes:
            self._send_json(413, {"error": "Payload exceeds maximum allowed size."})
            return
        raw = self.rfile.read(length) if length > 0 else b"{}"
        try:
            body = json.loads(raw.decode("utf-8"))
        except json.JSONDecodeError:
            self._send_json(400, {"error": "Invalid JSON body."})
            return
        status, data = handle_api_request("POST", self.path.split("?")[0], body)
        self._send_json(status, data)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the SEO Report Automator API server.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    server = HTTPServer((args.host, args.port), AutomatorRequestHandler)
    print(f"API server listening on http://{args.host}:{args.port}")
    server.serve_forever()


if __name__ == "__main__":
    main()
