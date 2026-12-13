"""What goes in and out of the transfer endpoints: the request body and the JSON replies."""

from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from wallet_flow.core.money import as_text, to_decimal, usd_text


@dataclass
class TransferRequest:
    to_address: str
    amount: Decimal
    currency: str
    note: str = ""

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "TransferRequest":
        """Raises KeyError, TypeError, ValueError or AttributeError when the body can't be read."""
        return cls(
            to_address=data["to_address"].strip(),
            amount=to_decimal(data["amount"]),
            currency=data["currency"].strip().upper(),
            note=data.get("note", ""),
        )


def quote_json(quote: dict[str, Any]) -> dict[str, Any]:
    return {
        **quote,
        "amount": as_text(quote["amount"]),
        "fee": as_text(quote["fee"]),
        "usd_amount": usd_text(quote["usd_amount"]),
        "usd_fee": usd_text(quote["usd_fee"]),
        "balances_after": {currency: as_text(amount) for currency, amount in quote["balances_after"].items()},
    }


def transfer_json(transfer: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": transfer["_id"],
        "to_address": transfer["to_address"],
        "contact": transfer["contact"],
        "amount": as_text(transfer["amount"]),
        "currency": transfer["currency"],
        "fee": as_text(transfer["fee"]),
        "fee_currency": transfer["fee_currency"],
        "usd_amount": usd_text(transfer["usd_amount"]),
        "note": transfer["note"],
        "status": transfer["status"],
        "provider_id": transfer["provider_id"],
        "created_at": transfer["created_at"].isoformat(),
    }
