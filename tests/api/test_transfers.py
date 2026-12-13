"""Transfer endpoints: quote, send, history, and every way a transfer is refused."""

import httpx

from tests.support.data import MEERA, RAVI
from tests.support.fake_provider import RecordingTransport


def balances(client) -> dict[str, str]:
    return {b["currency"]: b["amount"] for b in client.get("/api/wallet").get_json()["balances"]}


def test_quote_shows_fee_usd_and_balances_after_without_sending(client, provider_transport):
    response = client.post("/api/transfers/quote", json={"to_address": RAVI, "amount": "0.2", "currency": "ETH"})

    body = response.get_json()
    assert response.status_code == 200
    assert body["contact"] == "Ravi"
    assert (body["fee"], body["fee_currency"]) == ("0.0005", "BTC")
    assert body["usd_amount"] == "513.58"
    assert body["balances_after"] == {"ETH": "19.8", "BTC": "100.2495"}
    assert body["enough_funds"] is True
    assert not any(r.url.path == "/api/v1/transactions" for r in provider_transport.requests)


def test_send_debits_amount_and_fee_and_records_the_transfer(client):
    response = client.post(
        "/api/transfers", json={"to_address": RAVI, "amount": "0.2", "currency": "ETH", "note": "Dinner"}
    )

    body = response.get_json()
    assert response.status_code == 201
    assert body["status"] == "COMPLETED"
    assert (body["amount"], body["currency"], body["contact"], body["note"]) == ("0.2", "ETH", "Ravi", "Dinner")
    assert body["provider_id"] == "98765"
    assert balances(client) == {"BTC": "100.2495", "ETH": "19.8"}
    assert client.get(f"/api/transfers/{body['id']}").get_json()["id"] == body["id"]


def test_transfers_are_listed_newest_first(client):
    first = client.post("/api/transfers", json={"to_address": RAVI, "amount": "1", "currency": "ETH"}).get_json()
    second = client.post("/api/transfers", json={"to_address": MEERA, "amount": "0.5", "currency": "BTC"}).get_json()

    listed = client.get("/api/transfers?limit=10").get_json()["transfers"]

    assert [t["id"] for t in listed] == [second["id"], first["id"]]


def test_btc_send_charges_amount_and_fee_from_the_same_balance(client):
    client.post("/api/transfers", json={"to_address": MEERA, "amount": "0.25", "currency": "BTC"})
    client.post("/api/transfers", json={"to_address": MEERA, "amount": "0.05", "currency": "BTC"})

    assert balances(client)["BTC"] == "99.949"  # 100.25 - 0.25 - 0.05 - 2 x 0.0005, without trailing zeros


def test_insufficient_funds_returns_422_and_changes_nothing(client, provider_transport):
    response = client.post("/api/transfers", json={"to_address": RAVI, "amount": "25", "currency": "ETH"})

    assert response.status_code == 422
    assert response.get_json()["details"] == ["ETH: short by 5"]
    assert balances(client) == {"BTC": "100.25", "ETH": "20"}
    assert client.get("/api/transfers").get_json()["transfers"] == []
    assert not any(r.url.path == "/api/v1/transactions" for r in provider_transport.requests)


def test_bad_address_unsupported_coin_and_zero_amount_return_422(client):
    cases = [
        ({"to_address": "0x123", "amount": "1", "currency": "ETH"}, "Not a valid ETH address: 0x123"),
        ({"to_address": RAVI, "amount": "1", "currency": "DOGE"}, "Unsupported coin DOGE; use one of BTC, ETH"),
        ({"to_address": RAVI, "amount": "0", "currency": "ETH"}, "Amount must be more than 0"),
    ]
    for body, error in cases:
        response = client.post("/api/transfers", json=body)
        assert response.status_code == 422
        assert response.get_json()["error"] == error


def test_unreadable_body_returns_400(client):
    response = client.post("/api/transfers", json={"amount": "abc"})

    assert response.status_code == 400
    assert response.get_json()["error"] == "Invalid transfer body"


def test_unknown_transfer_returns_404(client):
    assert client.get("/api/transfers/nope").status_code == 404


def test_provider_failure_returns_502_and_changes_nothing(make_app):
    client = make_app(RecordingTransport(lambda request: httpx.Response(500))).test_client()

    response = client.post("/api/transfers", json={"to_address": RAVI, "amount": "1", "currency": "ETH"})

    assert response.status_code == 502
    assert client.get("/api/transfers").get_json()["transfers"] == []
