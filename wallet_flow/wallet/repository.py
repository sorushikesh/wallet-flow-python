"""MongoDB storage for balances: one document per coin, {_id: "ETH", amount: Decimal128}."""

import logging
from decimal import Decimal

from bson.decimal128 import Decimal128
from pymongo.collection import Collection

from wallet_flow.core.money import as_text, to_decimal

log = logging.getLogger(__name__)


class BalanceRepository:
    def __init__(self, collection: Collection):
        self._balances = collection

    def all(self) -> dict[str, Decimal]:
        balances = {doc["_id"]: to_decimal(doc["amount"]) for doc in self._balances.find().sort("_id", 1)}
        log.debug("Loaded %d balances", len(balances))
        return balances

    def set(self, currency: str, amount: Decimal) -> None:
        self._balances.update_one({"_id": currency}, {"$set": {"amount": Decimal128(amount)}}, upsert=True)
        # Callers (transfers, dev seed) log why balances change; this records each write.
        log.debug("Balance of %s set to %s", currency, as_text(amount))
