"""HTTP endpoint to seed the ledger, used by the first request of the Postman collection."""

import logging

from flask import abort, request

from wallet_flow.dev import bp
from wallet_flow.dev.schemas import SeedRequest
from wallet_flow.dev.service import reset_ledger
from wallet_flow.extensions import get_db

log = logging.getLogger(__name__)


@bp.post("/seed")
def seed():
    # Who asked matters for an endpoint that wipes data, so log it before anything else can fail.
    log.info("Ledger reset requested from %s", request.remote_addr)
    try:
        seed_request = SeedRequest.from_dict(request.get_json())
    except (KeyError, TypeError, ValueError, AttributeError) as exc:
        log.info("Seed refused: unreadable body (%s: %s)", type(exc).__name__, exc)
        abort(400, "Invalid seed body")
    reset_ledger(get_db(), seed_request)
    return {"balances": len(seed_request.balances), "contacts": len(seed_request.contacts), "transfers": 0}
