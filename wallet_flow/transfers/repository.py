"""MongoDB storage for transfers: one document per transfer, amounts as Decimal128."""

from typing import Any

from pymongo.collection import Collection

from wallet_flow.core.money import from_mongo, to_mongo


class TransferRepository:
    def __init__(self, collection: Collection):
        self._transfers = collection

    def add(self, transfer: dict[str, Any]) -> None:
        self._transfers.insert_one(to_mongo(transfer))

    def get(self, transfer_id: str) -> dict[str, Any] | None:
        found = self._transfers.find_one({"_id": transfer_id})
        return from_mongo(found) if found else None

    def list_recent(self, limit: int = 20) -> list[dict[str, Any]]:
        return [from_mongo(t) for t in self._transfers.find().sort("created_at", -1).limit(limit)]
