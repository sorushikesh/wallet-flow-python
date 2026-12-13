"""MongoDB storage for contacts: one document per name, {_id: name, name, address, currency}."""

import logging
from typing import Any

from pymongo.collection import Collection

log = logging.getLogger(__name__)


class ContactRepository:
    def __init__(self, collection: Collection):
        self._contacts = collection

    def list(self) -> list[dict[str, Any]]:
        contacts = list(self._contacts.find({}, {"_id": 0}).sort("name", 1))
        log.debug("Loaded %d contacts", len(contacts))
        return contacts

    def save(self, name: str, address: str, currency: str) -> dict[str, Any]:
        contact = {"name": name, "address": address, "currency": currency}
        result = self._contacts.replace_one({"_id": name}, contact, upsert=True)
        action = "Added" if result.upserted_id is not None else "Updated"
        log.info("%s contact %s: %s address %s", action, name, currency, address)
        return contact

    def delete(self, name: str) -> bool:
        deleted = self._contacts.delete_one({"_id": name}).deleted_count == 1
        if deleted:
            log.info("Deleted contact %s", name)
        return deleted

    def name_for(self, address: str) -> str | None:
        contact = self._contacts.find_one({"address": address})
        return contact["name"] if contact else None
