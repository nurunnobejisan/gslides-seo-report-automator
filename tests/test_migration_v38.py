import json

from backend.storage.sqlite_repository import SQLiteReportRepository
from backend.storage.sqlite_to_postgres import export_sqlite_snapshot


def test_sqlite_export_snapshot_preserves_counts(tmp_path):
    db_file = str(tmp_path / "source.db")
    out_file = str(tmp_path / "snapshot.json")

    repo = SQLiteReportRepository(db_file)
    repo.save_client("c1", "Hotel One", "2026-12-01T00:00:00Z")
    repo.save_report("r1", {"ok": True}, {"generated_at": "2026-12-02T00:00:00Z"}, client_id="c1")

    counts = export_sqlite_snapshot(db_file, out_file)
    assert counts == {"clients": 1, "reports": 1}

    data = json.loads(open(out_file, encoding="utf-8").read())
    assert data["schema_version"] == "3.8.0"
    assert len(data["clients"]) == 1
    assert len(data["reports"]) == 1
