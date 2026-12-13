"""MongoDB storage for contacts: one document per name, {_id: name, name, address, currency}."""

from typing import Any

from pymongo.collection import Collection


class ContactRepository:
    def __init__(self, collection: Collection):
        self._contacts = collection

    def list(self) -> list[dict[str, Any]]:
        return list(self._contacts.find({}, {"_id": 0}).sort("name", 1))

    def save(self, name: str, address: str, currency: str) -> dict[str, Any]:
        contact = {"name": name, "address": address, "currency": currency}
        self._contacts.replace_one({"_id": name}, contact, upsert=True)
        return contact

    def delete(self, name: str) -> bool:
        return self._contacts.delete_one({"_id": name}).deleted_count == 1

    def name_for(self, address: str) -> str | None:
        contact = self._contacts.find_one({"address": address})
        return contact["name"] if contact else None
