"""The seed endpoint behind the first Postman request."""

from tests.support.data import RAVI, SEED
from wallet_flow import create_app


def test_seed_resets_the_ledger(client):
    client.post("/api/transfers", json={"to_address": RAVI, "amount": "1", "currency": "ETH"})

    response = client.post("/api/dev/seed", json=SEED)

    assert response.status_code == 200
    assert response.get_json() == {"balances": 2, "contacts": 3, "transfers": 0}
    assert client.get("/api/transfers").get_json()["transfers"] == []
    assert client.get("/api/wallet").get_json()["total_usd"] == "4296511.22"


def test_seed_with_bad_contact_address_returns_422_and_changes_nothing(client):
    bad = {"balances": {"BTC": "1"}, "contacts": [{"name": "Bad", "address": "bc1short", "currency": "BTC"}]}

    response = client.post("/api/dev/seed", json=bad)

    assert response.status_code == 422
    assert len(client.get("/api/contacts").get_json()["contacts"]) == 3


def test_seed_with_unreadable_body_returns_400(client):
    assert client.post("/api/dev/seed", json={"contacts": []}).status_code == 400


def test_seed_endpoint_is_not_registered_in_production():
    app = create_app("production")

    assert app.test_client().post("/api/dev/seed", json=SEED).status_code == 404
