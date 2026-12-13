"""MongoDB storage for balances: one document per coin, {_id: "ETH", amount: Decimal128}."""

from decimal import Decimal

from bson.decimal128 import Decimal128
from pymongo.collection import Collection

from wallet_flow.core.money import to_decimal


class BalanceRepository:
    def __init__(self, collection: Collection):
        self._balances = collection

    def all(self) -> dict[str, Decimal]:
        return {doc["_id"]: to_decimal(doc["amount"]) for doc in self._balances.find().sort("_id", 1)}

    def set(self, currency: str, amount: Decimal) -> None:
        self._balances.update_one({"_id": currency}, {"$set": {"amount": Decimal128(amount)}}, upsert=True)
