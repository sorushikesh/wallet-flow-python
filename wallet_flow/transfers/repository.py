"""MongoDB storage for transfers: one document per transfer, amounts as Decimal128."""

import logging
from typing import Any

from pymongo.collection import Collection

from wallet_flow.core.money import from_mongo, to_mongo

log = logging.getLogger(__name__)


class TransferRepository:
    def __init__(self, collection: Collection):
        self._transfers = collection

    def add(self, transfer: dict[str, Any]) -> None:
        self._transfers.insert_one(to_mongo(transfer))
        # The service logs the completed transfer at INFO; this only confirms the write.
        log.debug("Stored transfer %s", transfer["_id"])

    def get(self, transfer_id: str) -> dict[str, Any] | None:
        found = self._transfers.find_one({"_id": transfer_id})
        if found is None:
            log.debug("No stored transfer with id %s", transfer_id)
            return None
        return from_mongo(found)

    def list_recent(self, limit: int = 20) -> list[dict[str, Any]]:
        transfers = [from_mongo(t) for t in self._transfers.find().sort("created_at", -1).limit(limit)]
        log.debug("Loaded %d transfers (limit %d)", len(transfers), limit)
        return transfers
