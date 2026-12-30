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


def handle_api_request(
    method: str,
    path: str,
    body: Dict[str, Any] | None = None,
) -> Tuple[int, Dict[str, Any]]:
    """Pure request router (easy to unit test without opening a socket)."""
    if method == "GET" and path == "/api/health":
        return 200, {"status": "ok", "version": "4.0.0", "env": CONFIG.env}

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
