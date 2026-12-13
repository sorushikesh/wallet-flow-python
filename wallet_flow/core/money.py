"""Small helpers for amounts: exact decimals in code, Decimal128 in MongoDB, plain text in JSON."""

from decimal import Decimal, InvalidOperation
from typing import Any

from bson.decimal128 import Decimal128

CENT = Decimal("0.01")


def to_decimal(value: object) -> Decimal:
    """Read an amount from JSON or MongoDB. Raises ValueError when it is not a number."""
    if isinstance(value, Decimal128):
        return value.to_decimal()
    try:
        return Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError(f"not an amount: {value!r}") from exc


def usd(amount: Decimal, rate: Decimal | None) -> Decimal | None:
    return (amount * rate).quantize(CENT) if rate is not None else None


def as_text(amount: Decimal | None) -> str | None:
    """Coin amounts for JSON: plain text, no trailing zeros, never in exponent form (0.0005, 19.8, 20)."""
    return None if amount is None else f"{amount.normalize():f}"


def usd_text(amount: Decimal | None) -> str | None:
    """USD values for JSON, always with cents: 513.58, 51357.80."""
    return None if amount is None else f"{amount.quantize(CENT):f}"


def to_mongo(document: dict[str, Any]) -> dict[str, Any]:
    return {key: Decimal128(value) if isinstance(value, Decimal) else value for key, value in document.items()}


def from_mongo(document: dict[str, Any]) -> dict[str, Any]:
    return {key: value.to_decimal() if isinstance(value, Decimal128) else value for key, value in document.items()}
