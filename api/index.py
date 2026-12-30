"""Vercel Python Function entrypoint delegating directly to backend.api.server."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.api.server import AutomatorRequestHandler


class handler(AutomatorRequestHandler):
    """Vercel serverless HTTP handler reusing AutomatorRequestHandler."""
