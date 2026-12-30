import json
from http.server import BaseHTTPRequestHandler
from pathlib import Path

from api.index import handler
from backend.api.server import AutomatorRequestHandler


def test_vercel_entrypoint_and_routing():
    assert issubclass(handler, AutomatorRequestHandler)
    assert issubclass(handler, BaseHTTPRequestHandler)

    cfg = json.loads((Path(__file__).resolve().parent.parent / "vercel.json").read_text())
    builds = {b["src"]: b["use"] for b in cfg["builds"]}
    assert builds.get("api/index.py") == "@vercel/python"
    assert builds.get("index.html") == "@vercel/static"
    assert cfg["routes"][0] == {"src": "/api/(.*)", "dest": "/api/index.py"}
