"""Wallet endpoints, and how the app talks to the provider."""


def test_wallet_shows_balances_in_usd_and_total(client):
    body = client.get("/api/wallet").get_json()

    assert body["balances"] == [
        {"currency": "BTC", "amount": "100.25", "usd_value": "4245153.42"},
        {"currency": "ETH", "amount": "20", "usd_value": "51357.80"},
    ]
    assert body["total_usd"] == "4296511.22"
    assert body["rates"]["ETH"] == "2567.89"


def test_rates(client):
    assert client.get("/api/wallet/rates").get_json() == {"BTC": "42345.67", "ETH": "2567.89", "USD": "1.00"}


def test_provider_login_happens_once_and_token_is_reused(client, provider_transport):
    client.get("/api/wallet")
    client.get("/api/wallet")

    logins = [r for r in provider_transport.requests if r.url.path == "/api/v1/login"]
    rate_calls = [r for r in provider_transport.requests if r.url.path == "/api/v1/exchange_rates"]
    assert len(logins) == 1
    assert all(r.headers["Authorization"] == "Bearer eyJ.fake.token" for r in rate_calls)
