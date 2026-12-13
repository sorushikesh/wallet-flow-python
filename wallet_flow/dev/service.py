"""Reset the ledger: clear balances, contacts and transfers, then load the seed. No Flask here."""

from pymongo.database import Database

from wallet_flow.contacts.repository import ContactRepository
from wallet_flow.core.addresses import check_address
from wallet_flow.core.exceptions import ValidationError
from wallet_flow.dev.schemas import SeedRequest
from wallet_flow.wallet.repository import BalanceRepository


def reset_ledger(db: Database, seed: SeedRequest) -> None:
    """Checks the whole seed first, so a bad seed changes nothing."""
    negative = [currency for currency, amount in seed.balances.items() if amount < 0]
    if negative:
        raise ValidationError("Balances can't be negative", negative)
    for contact in seed.contacts:
        check_address(contact.currency, contact.address)

    for name in ("balances", "contacts", "transfers"):
        db[name].delete_many({})
    balances = BalanceRepository(db["balances"])
    for currency, amount in seed.balances.items():
        balances.set(currency, amount)
    contacts = ContactRepository(db["contacts"])
    for contact in seed.contacts:
        contacts.save(contact.name, contact.address, contact.currency)
