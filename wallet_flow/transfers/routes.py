"""HTTP endpoints for transfers. Views only read the request, call the service and shape the JSON."""

import logging

from flask import abort, request

from wallet_flow.contacts.repository import ContactRepository
from wallet_flow.extensions import get_db, get_provider
from wallet_flow.transfers import bp
from wallet_flow.transfers.repository import TransferRepository
from wallet_flow.transfers.schemas import TransferRequest, quote_json, transfer_json
from wallet_flow.transfers.service import TransferService
from wallet_flow.wallet.repository import BalanceRepository

log = logging.getLogger(__name__)


def _service() -> TransferService:
    db = get_db()
    return TransferService(
        get_provider(),
        BalanceRepository(db["balances"]),
        TransferRepository(db["transfers"]),
        ContactRepository(db["contacts"]),
    )


def _transfer_request() -> TransferRequest:
    try:
        return TransferRequest.from_dict(request.get_json())
    except (KeyError, TypeError, ValueError, AttributeError) as exc:
        # The 400 handler only sees the generic message, so the reason is logged here.
        log.info("Transfer refused: unreadable body (%s: %s)", type(exc).__name__, exc)
        abort(400, "Invalid transfer body")


@bp.post("/quote")
def quote_transfer():
    return quote_json(_service().quote(_transfer_request()))


@bp.post("")
def send_transfer():
    return transfer_json(_service().send(_transfer_request())), 201


@bp.get("")
def list_transfers():
    limit = request.args.get("limit", 20, type=int)
    return {"transfers": [transfer_json(t) for t in _service().list_recent(limit)]}


@bp.get("/<transfer_id>")
def get_transfer(transfer_id: str):
    return transfer_json(_service().get(transfer_id))
