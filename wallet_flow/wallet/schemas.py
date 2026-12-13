"""JSON replies for the wallet endpoints."""

from decimal import Decimal
from typing import Any

from wallet_flow.core.money import as_text, usd_text


def rates_json(rates: dict[str, Decimal]) -> dict[str, str | None]:
    return {currency: usd_text(rate) for currency, rate in rates.items()}


def overview_json(overview: dict[str, Any]) -> dict[str, Any]:
    return {
        "balances": [
            {"currency": b["currency"], "amount": as_text(b["amount"]), "usd_value": usd_text(b["usd_value"])}
            for b in overview["balances"]
        ],
        "total_usd": usd_text(overview["total_usd"]),
        "rates": rates_json(overview["rates"]),
    }
