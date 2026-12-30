"""SQLite persistent repository implementation (survives backend restarts).

Uses parameterized queries only and enforces client-level isolation on lookups.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional


class SQLiteReportRepository:
    """Zero-dependency persistent repository for clients, reports, and history."""

    def __init__(self, db_path: str = "data/automator.db") -> None:
        self.db_path = db_path
        self._mem_conn: Optional[sqlite3.Connection] = None
        if db_path != ":memory:":
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        else:
            self._mem_conn = sqlite3.connect(":memory:", check_same_thread=False)
            self._mem_conn.row_factory = sqlite3.Row
            self._mem_conn.execute("PRAGMA foreign_keys = ON;")
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        if self._mem_conn is not None:
            return self._mem_conn
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS clients (
                    client_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    website_url TEXT DEFAULT '',
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS reports (
                    report_id TEXT PRIMARY KEY,
                    client_id TEXT NOT NULL,
                    record_json TEXT NOT NULL,
                    summary_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (client_id) REFERENCES clients(client_id) ON DELETE CASCADE
                );
                CREATE INDEX IF NOT EXISTS idx_reports_client_id ON reports(client_id);
                """
            )

    def save_client(
        self,
        client_id: str,
        name: str,
        created_at: str,
        website_url: str = "",
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO clients (client_id, name, website_url, created_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(client_id) DO UPDATE SET name=excluded.name, website_url=excluded.website_url
                """,
                (client_id, name, website_url, created_at),
            )

    def get_client(self, client_id: str) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT client_id, name, website_url, created_at FROM clients WHERE client_id = ?",
                (client_id,),
            ).fetchone()
            return dict(row) if row else None

    def list_clients(self) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT client_id, name, website_url, created_at FROM clients ORDER BY created_at DESC"
            ).fetchall()
            return [dict(r) for r in rows]

    def save_report(
        self,
        report_id: str,
        record: Dict[str, Any],
        summary: Dict[str, Any],
        *,
        client_id: str = "default",
    ) -> None:
        created_at = str(summary.get("generated_at") or "")
        with self._connect() as conn:
            # Ensure client row exists for FK integrity
            conn.execute(
                """
                INSERT OR IGNORE INTO clients (client_id, name, website_url, created_at)
                VALUES (?, ?, '', ?)
                """,
                (client_id, str(summary.get("client_name") or client_id), created_at),
            )
            conn.execute(
                """
                INSERT OR REPLACE INTO reports (report_id, client_id, record_json, summary_json, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (report_id, client_id, json.dumps(record), json.dumps(summary), created_at),
            )

    def get_report(self, report_id: str, *, client_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            if client_id is not None:
                row = conn.execute(
                    "SELECT record_json FROM reports WHERE report_id = ? AND client_id = ?",
                    (report_id, client_id),
                ).fetchone()
            else:
                row = conn.execute(
                    "SELECT record_json FROM reports WHERE report_id = ?",
                    (report_id,),
                ).fetchone()
            return json.loads(row["record_json"]) if row else None

    def list_history(self, *, client_id: Optional[str] = None) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            if client_id is not None:
                rows = conn.execute(
                    "SELECT summary_json FROM reports WHERE client_id = ? ORDER BY created_at DESC",
                    (client_id,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT summary_json FROM reports ORDER BY created_at DESC"
                ).fetchall()
            return [json.loads(r["summary_json"]) for r in rows]
