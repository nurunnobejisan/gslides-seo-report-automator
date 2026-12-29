"""Storage repository abstraction for future PostgreSQL/Supabase persistence."""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Protocol


class ReportRepository(Protocol):
    def save_report(self, report_id: str, record: Dict[str, Any], summary: Dict[str, Any]) -> None: ...
    def get_report(self, report_id: str) -> Optional[Dict[str, Any]]: ...
    def list_history(self) -> List[Dict[str, Any]]: ...


class InMemoryReportRepository:
    """Ephemeral in-memory store for local development and testing."""

    def __init__(self) -> None:
        self._reports: Dict[str, Dict[str, Any]] = {}
        self._history: List[Dict[str, Any]] = []

    def save_report(self, report_id: str, record: Dict[str, Any], summary: Dict[str, Any]) -> None:
        self._reports[report_id] = record
        self._history.insert(0, summary)

    def get_report(self, report_id: str) -> Optional[Dict[str, Any]]:
        return self._reports.get(report_id)

    def list_history(self) -> List[Dict[str, Any]]:
        return list(self._history)

    def clear(self) -> None:
        self._reports.clear()
        self._history.clear()
