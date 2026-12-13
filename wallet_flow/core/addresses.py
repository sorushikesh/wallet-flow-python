"""Address format rules per coin. This checks the format only, not checksums."""

import re

from wallet_flow.core.exceptions import ValidationError

ADDRESS_PATTERNS = {
    "BTC": re.compile(r"bc1[02-9ac-hj-np-z]{11,71}|[13][1-9A-HJ-NP-Za-km-z]{25,34}"),
    "ETH": re.compile(r"0x[0-9a-fA-F]{40}"),
}


def check_address(currency: str, address: str) -> None:
    pattern = ADDRESS_PATTERNS.get(currency)
    if pattern is None:
        raise ValidationError(f"Unsupported coin {currency}; use one of {', '.join(ADDRESS_PATTERNS)}")
    if not pattern.fullmatch(address):
        raise ValidationError(f"Not a valid {currency} address: {address}")
