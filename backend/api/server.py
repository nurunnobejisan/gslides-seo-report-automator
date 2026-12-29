"""Zero-dependency HTTP API server connecting the SaaS UI to the Python backend.

Run locally:
  python3 -m backend.api.server --port 8000
"""

from __future__ import annotations

import argparse
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any, Dict, List, Tuple

from backend.core.config import AppConfig
from backend.metrics.metric_dictionary import export_dictionary
from backend.orchestration.job_manager import JobManager
from backend.orchestration.pipeline import run_backend_pipeline
from backend.reporting.report_blueprint import export_blueprint
from backend.reporting.report_builder import build_report_ready_json
from data_validator import validate_report_data

CONFIG = AppConfig()
JOB_MANAGER = JobManager()
REPORT_HISTORY: List[Dict[str, Any]] = []


def handle_api_request(
    method: str,
    path: str,
    body: Dict[str, Any] | None = None,
) -> Tuple[int, Dict[str, Any]]:
    """Pure request router (easy to unit test without opening a socket)."""
    if method == "GET" and path == "/api/health":
        return 200, {"status": "ok", "version": "2.4.0", "env": CONFIG.env}

    if method == "GET" and path == "/api/metrics/dictionary":
        return 200, {"metrics": export_dictionary()}

    if method == "GET" and path == "/api/blueprint":
        return 200, {"slides": export_blueprint()}

    if method == "GET" and path == "/api/history":
        return 200, {"reports": REPORT_HISTORY}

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
        REPORT_HISTORY.insert(
            0,
            {
                "job_id": pipeline_res["job"]["job_id"],
                "client_name": report_json["report_metadata"]["client_name"],
                "reporting_period": report_json["report_metadata"]["reporting_period"],
                "state": pipeline_res["job"]["state"],
                "generated_at": report_json["report_metadata"]["generated_at"],
            },
        )
        return 200, {"job": pipeline_res["job"], "report": report_json}

    return 404, {"error": f"Route not found: {method} {path}"}


class AutomatorRequestHandler(BaseHTTPRequestHandler):
    def _send_json(self, status: int, data: Dict[str, Any]) -> None:
        raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Access-Control-Allow-Origin", "*")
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
