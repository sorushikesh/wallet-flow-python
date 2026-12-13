"""Wallet overview: what you hold and what it is worth in USD. No Flask here."""

import logging
from decimal import Decimal
from typing import Any

from wallet_flow.clients import WalletProvider
from wallet_flow.core.money import usd, usd_text
from wallet_flow.wallet.repository import BalanceRepository

log = logging.getLogger(__name__)


class WalletService:
    def __init__(self, provider: WalletProvider, balances: BalanceRepository):
        self._provider = provider
        self._balances = balances

    def overview(self) -> dict[str, Any]:
        rates = self._provider.exchange_rates()
        balances = [
            {"currency": currency, "amount": amount, "usd_value": usd(amount, rates.get(currency))}
            for currency, amount in self._balances.all().items()
        ]
        unpriced = [b["currency"] for b in balances if b["usd_value"] is None]
        if unpriced:
            # These coins are left out of total_usd, so the total is lower than what is held.
            log.warning("No exchange rate for %s; left out of the USD total", ", ".join(unpriced))
        total = sum((b["usd_value"] for b in balances if b["usd_value"] is not None), Decimal(0))
        log.debug("Wallet overview: %d balances worth %s USD", len(balances), usd_text(total))
        return {"balances": balances, "total_usd": total, "rates": rates}

    def rates(self) -> dict[str, Decimal]:
        rates = self._provider.exchange_rates()
        log.debug("Fetched exchange rates for %d currencies", len(rates))
        return rates
