"""Dev blueprint: reset the ledger with opening balances and contacts. Not registered in production."""

from flask import Blueprint

bp = Blueprint("dev", __name__, url_prefix="/api/dev")

from wallet_flow.dev import routes  # noqa: E402,F401  (registers the routes on bp)
