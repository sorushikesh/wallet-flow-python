"""The seed body: {"balances": {"BTC": "100.25", ...}, "contacts": [{name, address, currency}, ...]}."""

from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from wallet_flow.contacts.schemas import ContactRequest
from wallet_flow.core.money import to_decimal


@dataclass
class SeedRequest:
    balances: dict[str, Decimal]
    contacts: list[ContactRequest]

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "SeedRequest":
        """Raises KeyError, TypeError, ValueError or AttributeError when the body can't be read."""
        return cls(
            balances={currency.strip().upper(): to_decimal(amount) for currency, amount in data["balances"].items()},
            contacts=[ContactRequest.from_dict(contact) for contact in data.get("contacts", [])],
        )
