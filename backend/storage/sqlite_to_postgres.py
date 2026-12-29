"""Non-destructive SQLite-to-PostgreSQL export and reconciliation helper (v3.8.0)."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any, Dict


def export_sqlite_snapshot(db_path: str, output_json: str) -> Dict[str, Any]:
    """Read-only export of SQLite clients and reports to JSON for safe PostgreSQL import."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        clients = [dict(r) for r in conn.execute("SELECT * FROM clients ORDER BY created_at").fetchall()]
        reports = [dict(r) for r in conn.execute("SELECT * FROM reports ORDER BY created_at").fetchall()]
    finally:
        conn.close()

    snapshot = {
        "schema_version": "3.8.0",
        "counts": {"clients": len(clients), "reports": len(reports)},
        "clients": clients,
        "reports": reports,
    }
    Path(output_json).parent.mkdir(parents=True, exist_ok=True)
    Path(output_json).write_text(json.dumps(snapshot, indent=2), encoding="utf-8")
    return snapshot["counts"]
