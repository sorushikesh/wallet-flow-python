"""The wallet provider client: one per app, shared across requests."""

from flask import Flask, current_app

from wallet_flow.clients.wallet_provider import WalletProvider


def init_app(app: Flask) -> None:
    # Tests pass an httpx client with a fake transport in PROVIDER_HTTP_CLIENT.
    app.extensions["wallet_provider"] = WalletProvider(
        app.config["PROVIDER_URL"],
        app.config["PROVIDER_USERNAME"],
        app.config["PROVIDER_PASSWORD"],
        app.config.get("PROVIDER_HTTP_CLIENT"),
        slow_call_ms=app.config["PROVIDER_SLOW_CALL_MS"],
    )


def get_provider() -> WalletProvider:
    return current_app.extensions["wallet_provider"]
