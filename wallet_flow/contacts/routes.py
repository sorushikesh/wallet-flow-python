"""HTTP endpoints for contacts."""

import logging

from flask import abort, request

from wallet_flow.contacts import bp
from wallet_flow.contacts.repository import ContactRepository
from wallet_flow.contacts.schemas import ContactRequest
from wallet_flow.core.addresses import check_address
from wallet_flow.core.exceptions import NotFoundError
from wallet_flow.extensions import get_db

log = logging.getLogger(__name__)


def _contacts() -> ContactRepository:
    return ContactRepository(get_db()["contacts"])


@bp.get("")
def list_contacts():
    return {"contacts": _contacts().list()}


@bp.post("")
def save_contact():
    try:
        contact = ContactRequest.from_dict(request.get_json())
    except (KeyError, TypeError, AttributeError) as exc:
        log.info("Contact refused: unreadable body (%s: %s)", type(exc).__name__, exc)
        abort(400, "Invalid contact body")
    check_address(contact.currency, contact.address)
    return _contacts().save(contact.name, contact.address, contact.currency), 201


@bp.delete("/<name>")
def delete_contact(name: str):
    if not _contacts().delete(name):
        raise NotFoundError(f"No contact named {name}")
    return "", 204
