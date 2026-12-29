from backend.api.server import handle_api_request


def test_api_clients_create_and_list():
    s, bad = handle_api_request("POST", "/api/clients", {"name": ""})
    assert s == 400

    s, created = handle_api_request(
        "POST",
        "/api/clients",
        {"name": "V4 Test Hotel", "website_url": "https://v4hotel.example"},
    )
    assert s == 201
    assert created["client"]["name"] == "V4 Test Hotel"

    s, listed = handle_api_request("GET", "/api/clients")
    assert s == 200
    assert any(c["name"] == "V4 Test Hotel" for c in listed["clients"])
