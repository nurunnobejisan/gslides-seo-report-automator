import pytest

from backend.clients.service import ClientService


def test_client_service_crud_and_validation(tmp_path):
    from backend.storage.sqlite_repository import SQLiteReportRepository

    repo = SQLiteReportRepository(str(tmp_path / "clients.db"))
    svc = ClientService(repo)

    c = svc.create_client("Sheraton Fort Worth", "https://marriott.com")
    assert c["name"] == "Sheraton Fort Worth"
    assert svc.get_client(c["client_id"])["website_url"] == "https://marriott.com"
    assert len(svc.list_clients()) == 1

    with pytest.raises(ValueError):
        svc.create_client("   ")
