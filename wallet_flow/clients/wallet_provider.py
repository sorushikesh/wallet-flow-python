"""HTTP client for the wallet provider: the Beeceptor crypto wallet sandbox.

The sandbox returns fixed sample replies, so the app keeps its own ledger and uses
the provider for login, exchange rates, fee estimates and sending.

Logging: login and sends at INFO, every call and its result at DEBUG, slow calls and
failures at WARNING. Request bodies and headers are never logged: they carry the
login password and the bearer token.
"""

import logging
import time
from decimal import Decimal
from json import JSONDecodeError
from typing import Any

import httpx

log = logging.getLogger(__name__)

# How much of a provider error reply goes into the log.
ERROR_BODY_LIMIT = 200


class WalletProvider:
    def __init__(
        self,
        base_url: str,
        username: str,
        password: str,
        http: httpx.Client | None = None,
        slow_call_ms: float = 2000.0,
    ):
        self._http = http or httpx.Client(timeout=10.0)
        self._base_url = base_url.rstrip("/")
        self._username = username
        self._password = password
        self._slow_call_ms = slow_call_ms
        self._token: str | None = None
        self._token_expires_at = 0.0

    def _auth_header(self) -> dict[str, str]:
        """Log in when there is no token or it is about to expire, then reuse it."""
        if self._token is None or time.time() >= self._token_expires_at:
            reason = "no token yet" if self._token is None else "token expired"
            log.info("Logging in to the wallet provider as %s (%s)", self._username, reason)
            credentials = {"username": self._username, "password": self._password}
            try:
                data = self._call("POST", "/api/v1/login", credentials, auth=False)
                self._token = data["access_token"]
                lifetime = int(data["expires_in"])
            except (httpx.HTTPError, KeyError, ValueError, TypeError) as exc:
                log.error("Login to the wallet provider failed: %s", _describe(exc))
                raise
            self._token_expires_at = time.time() + lifetime - 30
            log.info("Logged in to the wallet provider; token valid for %d s", lifetime)
        return {"Authorization": f"Bearer {self._token}"}

    def _call(self, method: str, path: str, body: dict[str, Any] | None = None, auth: bool = True) -> dict[str, Any]:
        headers = self._auth_header() if auth else {}
        started = time.perf_counter()
        try:
            response = self._http.request(method, f"{self._base_url}{path}", json=body, headers=headers)
        except httpx.HTTPError as exc:
            log.warning("Provider %s %s failed after %.1f ms: %s", method, path, _ms_since(started), _describe(exc))
            raise
        elapsed_ms = _ms_since(started)

        if response.is_error:
            log.warning(
                "Provider %s %s -> %s in %.1f ms; reply: %s",
                method,
                path,
                response.status_code,
                elapsed_ms,
                _snippet(response),
            )
        elif elapsed_ms >= self._slow_call_ms:
            log.warning("Slow provider call: %s %s -> %s in %.1f ms", method, path, response.status_code, elapsed_ms)
        else:
            log.debug("Provider %s %s -> %s in %.1f ms", method, path, response.status_code, elapsed_ms)
        response.raise_for_status()

        try:
            return response.json(parse_float=Decimal)
        except JSONDecodeError:
            log.error(
                "Provider %s %s returned a reply that isn't JSON (%s): %s",
                method,
                path,
                response.headers.get("content-type", "no content type"),
                _snippet(response),
            )
            raise

    def exchange_rates(self) -> dict[str, Decimal]:
        """USD price of each coin, e.g. {"BTC": Decimal("42345.67"), "ETH": ..., "USD": 1}."""
        rates = {currency: Decimal(str(rate)) for currency, rate in self._call("GET", "/api/v1/exchange_rates").items()}
        log.debug("Exchange rates: %s", ", ".join(f"{currency}={rate}" for currency, rate in rates.items()))
        return rates

    def transfer_fee(self, to_address: str, amount: Decimal, currency: str) -> tuple[Decimal, str]:
        """Fee estimate and the currency it is charged in."""
        # The provider's API takes amounts as JSON numbers.
        body = {"amount": float(amount), "currency": currency, "recipient_address": to_address}
        data = self._call("POST", "/api/v1/transaction_fee", body)
        fee, fee_currency = Decimal(str(data["fee"])), data["currency"]
        log.debug("Fee for %s %s: %s %s", amount, currency, fee, fee_currency)
        return fee, fee_currency

    def send(self, to_address: str, amount: Decimal, currency: str) -> dict[str, Any]:
        """Send a transfer; returns the provider's reply with its transaction id."""
        body = {"recipient_address": to_address, "amount": float(amount), "currency": currency}
        reply = self._call("POST", "/api/v1/transactions", body)
        log.info("Provider accepted %s %s to %s as transaction %s", amount, currency, to_address, reply.get("id"))
        return reply


def _ms_since(started: float) -> float:
    return (time.perf_counter() - started) * 1000


def _describe(exc: Exception) -> str:
    """The error's type as well as its text: a bare ReadTimeout or KeyError says little on its own."""
    text = str(exc)
    return f"{type(exc).__name__}: {text}" if text else type(exc).__name__


def _snippet(response: httpx.Response) -> str:
    """The start of a reply body, on one line, for the log."""
    text = " ".join(response.text.split())
    if len(text) > ERROR_BODY_LIMIT:
        return text[:ERROR_BODY_LIMIT] + "..."
    return text or "(empty)"
