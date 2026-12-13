"""What goes into the contact endpoints: the request body."""

from dataclasses import dataclass
from typing import Any


@dataclass
class ContactRequest:
    name: str
    address: str
    currency: str

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ContactRequest":
        """Raises KeyError, TypeError or AttributeError when the body can't be read."""
        return cls(
            name=data["name"].strip(),
            address=data["address"].strip(),
            currency=data["currency"].strip().upper(),
        )
