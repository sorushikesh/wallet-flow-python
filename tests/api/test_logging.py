"""Logging: request ids, the access log line, transfer events, and no secrets in the output."""

import logging
from decimal import Decimal

import httpx
import pytest

from tests.support.data import RAVI, SEED
from tests.support.fake_provider import handler
from wallet_flow import create_app
from wallet_flow.clients.wallet_provider import WalletProvider
from wallet_flow.extensions import get_db
from wallet_flow.wallet.repository import BalanceRepository


def test_each_response_carries_a_request_id(client):
    response = client.get("/api/wallet")

    assert len(response.headers["X-Request-ID"]) == 32


def test_a_request_id_sent_by_the_caller_is_kept(client, caplog):
    with caplog.at_level(logging.INFO, logger="wallet_flow"):
        response = client.get("/api/wallet", headers={"X-Request-ID": "abc-123"})

    assert response.headers["X-Request-ID"] == "abc-123"
    access = [r for r in caplog.records if r.name == "wallet_flow.access"]
    assert access[0].request_id == "abc-123"
    assert access[0].getMessage().startswith("GET /api/wallet -> 200 in ")


def test_a_sent_transfer_is_logged(client, caplog):
    with caplog.at_level(logging.INFO, logger="wallet_flow"):
        body = client.post("/api/transfers", json={"to_address": RAVI, "amount": "0.2", "currency": "ETH"}).get_json()

    messages = [r.getMessage() for r in caplog.records if r.name == "wallet_flow.transfers.service"]
    assert messages == [
        f"Sending 0.2 ETH to {RAVI}",
        f"Transfer {body['id']} completed (provider id 98765, fee 0.0005 BTC)",
    ]


def test_provider_login_and_token_are_never_logged(app, client, caplog):
    with caplog.at_level(logging.DEBUG, logger="wallet_flow"):
        client.post("/api/transfers", json={"to_address": RAVI, "amount": "0.2", "currency": "ETH"})

    assert any(r.name == "wallet_flow.clients.wallet_provider" for r in caplog.records)
    assert app.config["PROVIDER_PASSWORD"] not in caplog.text
    assert "eyJ.fake.token" not in caplog.text


def test_create_app_twice_keeps_one_handler(make_app, provider_transport):
    make_app(provider_transport)
    make_app(provider_transport)

    handlers = [h for h in logging.getLogger("wallet_flow").handlers if h.get_name() == "wallet_flow"]
    assert len(handlers) == 1


def provider(respond=handler, slow_call_ms: float = 2000.0) -> WalletProvider:
    return WalletProvider(
        "https://provider.test", "demo", "s3cret", httpx.Client(transport=httpx.MockTransport(respond)), slow_call_ms
    )


def provider_messages(caplog) -> list[str]:
    return [r.getMessage() for r in caplog.records if r.name == "wallet_flow.clients.wallet_provider"]


def test_provider_logs_login_reason_token_lifetime_and_sent_transaction(caplog):
    with caplog.at_level(logging.INFO, logger="wallet_flow"):
        provider().send(RAVI, Decimal("0.2"), "ETH")

    assert provider_messages(caplog) == [
        "Logging in to the wallet provider as demo (no token yet)",
        "Logged in to the wallet provider; token valid for 3600 s",
        f"Provider accepted 0.2 ETH to {RAVI} as transaction 98765",
    ]


def test_provider_error_reply_is_logged_with_its_body(caplog):
    def respond(request):
        if request.url.path == "/api/v1/login":
            return handler(request)
        return httpx.Response(503, text="maintenance\n" + "x" * 500)

    with caplog.at_level(logging.WARNING, logger="wallet_flow"), pytest.raises(httpx.HTTPStatusError):
        provider(respond).exchange_rates()

    (message,) = provider_messages(caplog)
    assert message.startswith("Provider GET /api/v1/exchange_rates -> 503 in ")
    assert message.endswith("; reply: maintenance " + "x" * 188 + "...")


def test_failed_login_and_network_error_type_are_logged(caplog):
    def respond(request):
        raise httpx.ConnectTimeout("timed out", request=request)

    with caplog.at_level(logging.WARNING, logger="wallet_flow"), pytest.raises(httpx.ConnectTimeout):
        provider(respond).exchange_rates()

    first, second = provider_messages(caplog)
    assert first.startswith("Provider POST /api/v1/login failed after ")
    assert first.endswith("ConnectTimeout: timed out")
    assert second == "Login to the wallet provider failed: ConnectTimeout: timed out"
    assert "s3cret" not in caplog.text


def test_slow_provider_call_is_a_warning(caplog):
    with caplog.at_level(logging.WARNING, logger="wallet_flow"):
        provider(slow_call_ms=0).exchange_rates()

    assert [m.split(" -> ")[0] for m in provider_messages(caplog)] == [
        "Slow provider call: POST /api/v1/login",
        "Slow provider call: GET /api/v1/exchange_rates",
    ]


def test_reply_that_is_not_json_is_logged(caplog):
    def respond(request):
        if request.url.path == "/api/v1/login":
            return handler(request)
        return httpx.Response(200, text="<html>oops</html>", headers={"content-type": "text/html"})

    with caplog.at_level(logging.ERROR, logger="wallet_flow"), pytest.raises(ValueError):
        provider(respond).exchange_rates()

    assert provider_messages(caplog) == [
        "Provider GET /api/v1/exchange_rates returned a reply that isn't JSON (text/html): <html>oops</html>"
    ]


def contact_messages(caplog) -> list[str]:
    return [r.getMessage() for r in caplog.records if r.name.startswith("wallet_flow.contacts")]


def test_contact_add_update_and_delete_are_logged(client, caplog):
    with caplog.at_level(logging.INFO, logger="wallet_flow"):
        client.post("/api/contacts", json={"name": "Asha", "address": RAVI, "currency": "eth"})
        client.post("/api/contacts", json={"name": "Asha", "address": RAVI, "currency": "ETH"})
        client.delete("/api/contacts/Asha")
        client.delete("/api/contacts/Asha")

    assert contact_messages(caplog) == [
        f"Added contact Asha: ETH address {RAVI}",
        f"Updated contact Asha: ETH address {RAVI}",
        "Deleted contact Asha",
    ]


def test_refused_contacts_are_logged(client, caplog):
    with caplog.at_level(logging.INFO, logger="wallet_flow"):
        client.post("/api/contacts", json={"name": "Bad", "address": "bc1short", "currency": "BTC"})
        client.post("/api/contacts", json={"name": "NoAddress", "currency": "BTC"})

    assert contact_messages(caplog) == ["Contact refused: unreadable body (KeyError: 'address')"]
    assert error_messages(caplog) == [
        "POST /api/contacts refused with 422: Not a valid BTC address: bc1short",
        "POST /api/contacts refused with 400: Invalid contact body",
    ]


def error_messages(caplog) -> list[str]:
    return [r.getMessage() for r in caplog.records if r.name == "wallet_flow.core.error_handlers"]


def test_refusal_reasons_are_logged_at_info(client, caplog):
    with caplog.at_level(logging.INFO, logger="wallet_flow"):
        client.delete("/api/contacts/Nobody")
        client.get("/api/no-such-route")
        client.post("/api/transfers", json={"to_address": RAVI, "amount": "500", "currency": "ETH"})

    records = [r for r in caplog.records if r.name == "wallet_flow.core.error_handlers"]
    assert {r.levelno for r in records} == {logging.INFO}
    not_found, no_route, no_funds = [r.getMessage() for r in records]
    assert not_found == "DELETE /api/contacts/Nobody refused with 404: No contact named Nobody"
    assert no_route.startswith("GET /api/no-such-route refused with 404: ")
    assert no_funds.startswith("POST /api/transfers refused with 422: Not enough funds for this transfer and its fee (")


def test_provider_failure_is_logged_as_an_error_with_its_type(make_app, caplog):
    def respond(request):
        raise httpx.ConnectError("connection refused", request=request)

    client = make_app(httpx.MockTransport(respond)).test_client()
    with caplog.at_level(logging.INFO, logger="wallet_flow"):
        assert client.get("/api/wallet").status_code == 502

    (record,) = [r for r in caplog.records if r.name == "wallet_flow.core.error_handlers"]
    assert record.levelno == logging.ERROR
    assert record.getMessage() == (
        "GET /api/wallet refused with 502: wallet provider call failed: ConnectError: connection refused"
    )


@pytest.mark.parametrize("bad_id", ["abc\x1b[31mFAKE", "x" * 65, "has space"])
def test_an_unsafe_request_id_is_replaced_and_reported(client, caplog, bad_id):
    with caplog.at_level(logging.INFO, logger="wallet_flow"):
        response = client.get("/api/wallet", headers={"X-Request-ID": bad_id})

    new_id = response.headers["X-Request-ID"]
    assert new_id != bad_id and len(new_id) == 32
    warning = next(r for r in caplog.records if r.levelno == logging.WARNING)
    assert warning.getMessage() == f"Ignored an invalid X-Request-ID header ({len(bad_id)} chars)"
    assert warning.request_id == new_id
    assert bad_id not in caplog.text


def test_an_empty_request_id_is_replaced_quietly(client, caplog):
    with caplog.at_level(logging.INFO, logger="wallet_flow"):
        response = client.get("/api/wallet", headers={"X-Request-ID": ""})

    assert len(response.headers["X-Request-ID"]) == 32
    assert not [r for r in caplog.records if r.levelno >= logging.WARNING]


def dev_messages(caplog) -> list[str]:
    return [r.getMessage() for r in caplog.records if r.name.startswith("wallet_flow.dev")]


def test_a_ledger_reset_logs_who_asked_what_was_wiped_and_what_was_loaded(client, caplog):
    client.post("/api/transfers", json={"to_address": RAVI, "amount": "1", "currency": "ETH"})

    with caplog.at_level(logging.INFO, logger="wallet_flow"):
        client.post("/api/dev/seed", json=SEED)

    assert dev_messages(caplog) == [
        "Ledger reset requested from 127.0.0.1",
        "Ledger cleared: 2 balances, 3 contacts and 1 transfers deleted",
        "Ledger seeded: opening balances 100.25 BTC, 20 ETH; 3 contacts",
    ]
    cleared = next(r for r in caplog.records if r.getMessage().startswith("Ledger cleared"))
    assert cleared.levelno == logging.WARNING


def test_a_refused_seed_logs_the_reason_and_clears_nothing(client, caplog):
    with caplog.at_level(logging.INFO, logger="wallet_flow"):
        client.post("/api/dev/seed", json={"contacts": []})
        client.post("/api/dev/seed", json={"balances": {"BTC": "-1"}})

    assert dev_messages(caplog) == [
        "Ledger reset requested from 127.0.0.1",
        "Seed refused: unreadable body (KeyError: 'balances')",
        "Ledger reset requested from 127.0.0.1",
    ]
    assert error_messages(caplog)[-1] == "POST /api/dev/seed refused with 422: Balances can't be negative (BTC)"


def test_startup_warns_only_when_the_seed_endpoint_is_on(caplog):
    with caplog.at_level(logging.WARNING, logger="wallet_flow"):
        create_app("production")
        assert not dev_messages(caplog)
        create_app("development")

    assert dev_messages(caplog) == [
        "Seed endpoint POST /api/dev/seed is enabled: it wipes balances, contacts and transfers"
    ]


def transfer_messages(caplog) -> list[str]:
    return [r.getMessage() for r in caplog.records if r.name.startswith("wallet_flow.transfers")]


def test_an_unreadable_transfer_body_logs_why(client, caplog):
    with caplog.at_level(logging.INFO, logger="wallet_flow"):
        client.post("/api/transfers", json={"to_address": RAVI, "currency": "ETH"})

    assert transfer_messages(caplog) == ["Transfer refused: unreadable body (KeyError: 'amount')"]
    assert error_messages(caplog) == ["POST /api/transfers refused with 400: Invalid transfer body"]


def test_transfer_details_are_logged_at_debug(client, caplog):
    with caplog.at_level(logging.DEBUG, logger="wallet_flow"):
        body = client.post("/api/transfers", json={"to_address": RAVI, "amount": "0.2", "currency": "ETH"}).get_json()
        client.get("/api/transfers?limit=5")
        client.get("/api/transfers/no-such-id")

    debug = [
        r.getMessage()
        for r in caplog.records
        if r.name.startswith("wallet_flow.transfers") and r.levelno == logging.DEBUG
    ]
    assert debug[0] == f"Quoted 0.2 ETH to {RAVI}: fee 0.0005 BTC, enough funds: True"
    assert debug[1].startswith("Balances after transfer: ")
    assert debug[2:] == [
        f"Stored transfer {body['id']}",
        "Listing up to 5 recent transfers",
        "Loaded 1 transfers (limit 5)",
        "No stored transfer with id no-such-id",
    ]


def wallet_records(caplog) -> list[logging.LogRecord]:
    return [r for r in caplog.records if r.name.startswith("wallet_flow.wallet")]


def test_wallet_reads_are_logged_at_debug(client, caplog):
    with caplog.at_level(logging.DEBUG, logger="wallet_flow"):
        client.get("/api/wallet")
        client.get("/api/wallet/rates")

    records = wallet_records(caplog)
    assert {r.levelno for r in records} == {logging.DEBUG}
    assert [r.getMessage() for r in records] == [
        "Loaded 2 balances",
        "Wallet overview: 2 balances worth 4296511.22 USD",
        "Fetched exchange rates for 3 currencies",
    ]


def test_a_sent_transfer_logs_each_balance_write(client, caplog):
    with caplog.at_level(logging.DEBUG, logger="wallet_flow"):
        client.post("/api/transfers", json={"to_address": RAVI, "amount": "0.2", "currency": "ETH"})

    writes = [m for m in (r.getMessage() for r in wallet_records(caplog)) if m.startswith("Balance of")]
    assert writes == ["Balance of ETH set to 19.8", "Balance of BTC set to 100.2495"]


def test_a_balance_without_an_exchange_rate_is_a_warning(app, client, caplog):
    with app.app_context():
        BalanceRepository(get_db()["balances"]).set("DOGE", Decimal("5"))

    with caplog.at_level(logging.WARNING, logger="wallet_flow"):
        body = client.get("/api/wallet").get_json()

    (record,) = wallet_records(caplog)
    assert record.getMessage() == "No exchange rate for DOGE; left out of the USD total"
    assert body["total_usd"] == "4296511.22"
