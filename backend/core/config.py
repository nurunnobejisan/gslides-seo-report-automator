"""Central configuration loaded safely from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class AppConfig:
    env: str = os.getenv("APP_ENV", "development")
    max_upload_bytes: int = int(os.getenv("MAX_UPLOAD_BYTES", str(15 * 1024 * 1024)))
    request_timeout_sec: int = int(os.getenv("REQUEST_TIMEOUT_SEC", "30"))
    allowed_extensions: tuple[str, ...] = (".csv", ".xlsx", ".pdf", ".json", ".txt")
    neutral_pct_threshold: float = float(os.getenv("NEUTRAL_PCT_THRESHOLD", "5.0"))
    neutral_pts_threshold: float = float(os.getenv("NEUTRAL_PTS_THRESHOLD", "2.0"))
    unusual_change_pct: float = float(os.getenv("UNUSUAL_CHANGE_PCT", "50.0"))
