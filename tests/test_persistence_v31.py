"""Persistence & multi-client isolation tests for SQLiteReportRepository (v3.1.0)."""

from backend.storage.sqlite_repository import SQLiteReportRepository


def test_sqlite_persists_across_instances_and_isolates_clients(tmp_path):
    db_file = str(tmp_path / "test_automator.db")

    # Instance 1: write two clients and two reports
    repo1 = SQLiteReportRepository(db_file)
    repo1.save_client("client_a", "Hotel Alpha", "2026-12-01T00:00:00Z", "https://alpha.example")
    repo1.save_client("client_b", "Hotel Beta", "2026-12-01T00:00:00Z", "https://beta.example")
    repo1.save_report(
        "rep_a1",
        {"metrics": {"organic_traffic": 8300}},
        {"report_id": "rep_a1", "client_name": "Hotel Alpha", "generated_at": "2026-12-02T00:00:00Z"},
        client_id="client_a",
    )
    repo1.save_report(
        "rep_b1",
        {"metrics": {"organic_traffic": 5100}},
        {"report_id": "rep_b1", "client_name": "Hotel Beta", "generated_at": "2026-12-03T00:00:00Z"},
        client_id="client_b",
    )

    # Instance 2: simulate backend restart with a fresh repository object
    repo2 = SQLiteReportRepository(db_file)
    assert repo2.get_client("client_a")["name"] == "Hotel Alpha"
    assert repo2.get_report("rep_a1", client_id="client_a")["metrics"]["organic_traffic"] == 8300

    # Multi-client isolation: client_b cannot access client_a's report
    assert repo2.get_report("rep_a1", client_id="client_b") is None
    assert len(repo2.list_history(client_id="client_a")) == 1
    assert len(repo2.list_history()) == 2
