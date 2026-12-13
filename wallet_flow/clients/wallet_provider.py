"""HTTP client for the wallet provider: the Beeceptor crypto wallet sandbox.

The sandbox returns fixed sample replies, so the app keeps its own ledger and uses
the provider for login, exchange rates, fee estimates and sending.
"""

import time
from decimal import Decimal
from typing import Any

import httpx


class WalletProvider:
    def __init__(self, base_url: str, username: str, password: str, http: httpx.Client | None = None):
        self._http = http or httpx.Client(timeout=10.0)
        self._base_url = base_url.rstrip("/")
        self._username = username
        self._password = password
        self._token: str | None = None
        self._token_expires_at = 0.0

    def _auth_header(self) -> dict[str, str]:
        """Log in when there is no token or it is about to expire, then reuse it."""
        if self._token is None or time.time() >= self._token_expires_at:
            credentials = {"username": self._username, "password": self._password}
            data = self._call("POST", "/api/v1/login", credentials, auth=False)
            self._token = data["access_token"]
            self._token_expires_at = time.time() + int(data["expires_in"]) - 30
        return {"Authorization": f"Bearer {self._token}"}

    def _call(self, method: str, path: str, body: dict[str, Any] | None = None, auth: bool = True) -> dict[str, Any]:
        headers = self._auth_header() if auth else {}
        response = self._http.request(method, f"{self._base_url}{path}", json=body, headers=headers)
        response.raise_for_status()
        return response.json(parse_float=Decimal)

    def exchange_rates(self) -> dict[str, Decimal]:
        """USD price of each coin, e.g. {"BTC": Decimal("42345.67"), "ETH": ..., "USD": 1}."""
        return {currency: Decimal(str(rate)) for currency, rate in self._call("GET", "/api/v1/exchange_rates").items()}

    def transfer_fee(self, to_address: str, amount: Decimal, currency: str) -> tuple[Decimal, str]:
        """Fee estimate and the currency it is charged in."""
        # The provider's API takes amounts as JSON numbers.
        body = {"amount": float(amount), "currency": currency, "recipient_address": to_address}
        data = self._call("POST", "/api/v1/transaction_fee", body)
        return Decimal(str(data["fee"])), data["currency"]

    def send(self, to_address: str, amount: Decimal, currency: str) -> dict[str, Any]:
        """Send a transfer; returns the provider's reply with its transaction id."""
        body = {"recipient_address": to_address, "amount": float(amount), "currency": currency}
        return self._call("POST", "/api/v1/transactions", body)
