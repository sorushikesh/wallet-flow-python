"""Wallet overview: what you hold and what it is worth in USD. No Flask here."""

from decimal import Decimal
from typing import Any

from wallet_flow.clients import WalletProvider
from wallet_flow.core.money import usd
from wallet_flow.wallet.repository import BalanceRepository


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
        total = sum((b["usd_value"] for b in balances if b["usd_value"] is not None), Decimal(0))
        return {"balances": balances, "total_usd": total, "rates": rates}

    def rates(self) -> dict[str, Decimal]:
        return self._provider.exchange_rates()
