"""A stand-in for the Beeceptor crypto wallet sandbox, following its documented sample replies.

Like the real sandbox, replies are fixed: the fee is always 0.0005 BTC and a send always
returns transaction 98765, whatever was asked.
"""

import json

import httpx

RATES = {"BTC": 42345.67, "ETH": 2567.89, "USD": 1.0}


def handler(request: httpx.Request) -> httpx.Response:
    path = request.url.path
    if request.method == "POST" and path == "/api/v1/login":
        return httpx.Response(200, json={"access_token": "eyJ.fake.token", "token_type": "bearer", "expires_in": 3600})
    if request.method == "GET" and path == "/api/v1/exchange_rates":
        return httpx.Response(200, json=RATES)
    if request.method == "POST" and path == "/api/v1/transaction_fee":
        return httpx.Response(200, json={"fee": 0.0005, "currency": "BTC"})
    if request.method == "POST" and path == "/api/v1/transactions":
        body = json.loads(request.content)
        return httpx.Response(
            200,
            json={
                "id": "98765",
                "to_address": body["recipient_address"],
                "type": "debit",
                "amount": 5.0,
                "currency": "ETH",
                "timestamp": "2023-07-24T16:30:00Z",
            },
        )
    return httpx.Response(404)


class RecordingTransport(httpx.MockTransport):
    """Keeps every request, so tests can check what was sent to the provider."""

    def __init__(self, respond=handler):
        self.requests: list[httpx.Request] = []

        def record(request: httpx.Request) -> httpx.Response:
            self.requests.append(request)
            return respond(request)

        super().__init__(record)
