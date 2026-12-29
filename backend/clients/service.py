"""Client management service backed by SQLiteReportRepository (v3.7.0)."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from backend.storage.sqlite_repository import SQLiteReportRepository


class ClientService:
    def __init__(self, repo: Optional[SQLiteReportRepository] = None) -> None:
        self.repo = repo or SQLiteReportRepository(":memory:")

    def create_client(self, name: str, website_url: str = "") -> Dict[str, Any]:
        cleaned = (name or "").strip()
        if not cleaned:
            raise ValueError("Client name is required.")
        client_id = str(uuid.uuid4())
        created_at = datetime.now(timezone.utc).isoformat()
        self.repo.save_client(client_id, cleaned, created_at, (website_url or "").strip())
        return {
            "client_id": client_id,
            "name": cleaned,
            "website_url": (website_url or "").strip(),
            "created_at": created_at,
        }

    def get_client(self, client_id: str) -> Optional[Dict[str, Any]]:
        return self.repo.get_client(client_id)

    def list_clients(self) -> List[Dict[str, Any]]:
        return self.repo.list_clients()
