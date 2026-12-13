"""Contact endpoints."""

from tests.support.data import RAVI


def test_contacts_list_add_and_delete(client):
    assert [c["name"] for c in client.get("/api/contacts").get_json()["contacts"]] == ["Corner Cafe", "Meera", "Ravi"]

    added = client.post("/api/contacts", json={"name": "Asha", "address": RAVI, "currency": "eth"})
    assert added.status_code == 201
    assert added.get_json() == {"name": "Asha", "address": RAVI, "currency": "ETH"}

    assert client.delete("/api/contacts/Asha").status_code == 204
    assert client.delete("/api/contacts/Asha").status_code == 404


def test_contact_with_bad_address_returns_422(client):
    response = client.post("/api/contacts", json={"name": "Bad", "address": "bc1short", "currency": "BTC"})

    assert response.status_code == 422
