"""Dev blueprint: reset the ledger with opening balances and contacts. Not registered in production."""

import logging

from flask import Blueprint
from flask.blueprints import BlueprintSetupState

bp = Blueprint("dev", __name__, url_prefix="/api/dev")


@bp.record_once
def _warn_seed_endpoint_enabled(state: BlueprintSetupState) -> None:
    # Says at startup that an endpoint able to wipe the ledger is live, so it is noticed if it is ever on by mistake.
    logging.getLogger(__name__).warning(
        "Seed endpoint POST %s/seed is enabled: it wipes balances, contacts and transfers", bp.url_prefix
    )


from wallet_flow.dev import routes  # noqa: E402,F401  (registers the routes on bp)
