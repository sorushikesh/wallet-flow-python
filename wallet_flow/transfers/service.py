"""Transfer use cases: quote, send, get and list. No Flask here, so it is easy to test and reuse."""

import logging
import uuid
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

from wallet_flow.clients import WalletProvider
from wallet_flow.contacts.repository import ContactRepository
from wallet_flow.core.addresses import check_address
from wallet_flow.core.exceptions import InsufficientFundsError, NotFoundError, ValidationError
from wallet_flow.core.money import as_text, usd
from wallet_flow.transfers.repository import TransferRepository
from wallet_flow.transfers.schemas import TransferRequest
from wallet_flow.wallet.repository import BalanceRepository

log = logging.getLogger(__name__)


class TransferService:
    def __init__(
        self,
        provider: WalletProvider,
        balances: BalanceRepository,
        transfers: TransferRepository,
        contacts: ContactRepository,
    ):
        self._provider = provider
        self._balances = balances
        self._transfers = transfers
        self._contacts = contacts

    def quote(self, request: TransferRequest) -> dict[str, Any]:
        """Check the transfer, get the fee, and work out the balances after it. Nothing is sent."""
        if request.amount <= 0:
            raise ValidationError("Amount must be more than 0")
        check_address(request.currency, request.to_address)

        fee, fee_currency = self._provider.transfer_fee(request.to_address, request.amount, request.currency)
        # The fee can be charged in another coin than the one sent, so costs are kept per coin.
        costs = {request.currency: request.amount}
        costs[fee_currency] = costs.get(fee_currency, Decimal(0)) + fee
        balances = self._balances.all()
        balances_after = {currency: balances.get(currency, Decimal(0)) - cost for currency, cost in costs.items()}
        rates = self._provider.exchange_rates()
        enough_funds = all(amount >= 0 for amount in balances_after.values())
        log.debug(
            "Quoted %s %s to %s: fee %s %s, enough funds: %s",
            as_text(request.amount),
            request.currency,
            request.to_address,
            as_text(fee),
            fee_currency,
            enough_funds,
        )

        return {
            "to_address": request.to_address,
            "contact": self._contacts.name_for(request.to_address),
            "amount": request.amount,
            "currency": request.currency,
            "fee": fee,
            "fee_currency": fee_currency,
            "usd_amount": usd(request.amount, rates.get(request.currency)),
            "usd_fee": usd(fee, rates.get(fee_currency)),
            "balances_after": balances_after,
            "enough_funds": enough_funds,
        }

    def send(self, request: TransferRequest) -> dict[str, Any]:
        quote = self.quote(request)
        if not quote["enough_funds"]:
            short = [f"{c}: short by {as_text(-amount)}" for c, amount in quote["balances_after"].items() if amount < 0]
            log.info("Transfer of %s %s refused: %s", as_text(request.amount), request.currency, "; ".join(short))
            raise InsufficientFundsError("Not enough funds for this transfer and its fee", short)

        log.info("Sending %s %s to %s", as_text(request.amount), request.currency, request.to_address)
        reply = self._provider.send(request.to_address, request.amount, request.currency)
        for currency, amount in quote["balances_after"].items():
            self._balances.set(currency, amount)
        log.debug(
            "Balances after transfer: %s",
            ", ".join(f"{as_text(amount)} {currency}" for currency, amount in quote["balances_after"].items()),
        )

        # The provider's reply is a fixed sample, so the ledger records our own request values.
        transfer = {
            "_id": str(uuid.uuid4()),
            "provider_id": str(reply.get("id", "")),
            "to_address": request.to_address,
            "contact": quote["contact"],
            "amount": request.amount,
            "currency": request.currency,
            "fee": quote["fee"],
            "fee_currency": quote["fee_currency"],
            "usd_amount": quote["usd_amount"],
            "note": request.note,
            "status": "COMPLETED",
            "created_at": datetime.now(UTC),
        }
        self._transfers.add(transfer)
        log.info(
            "Transfer %s completed (provider id %s, fee %s %s)",
            transfer["_id"],
            transfer["provider_id"],
            as_text(quote["fee"]),
            quote["fee_currency"],
        )
        return self.get(transfer["_id"])

    def get(self, transfer_id: str) -> dict[str, Any]:
        transfer = self._transfers.get(transfer_id)
        if transfer is None:
            raise NotFoundError(f"No transfer with id {transfer_id}")
        return transfer

    def list_recent(self, limit: int = 20) -> list[dict[str, Any]]:
        log.debug("Listing up to %d recent transfers", limit)
        return self._transfers.list_recent(limit)
