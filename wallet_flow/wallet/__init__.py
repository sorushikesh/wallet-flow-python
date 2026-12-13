"""Wallet blueprint: balances with their USD value, and exchange rates."""

from flask import Blueprint

bp = Blueprint("wallet", __name__, url_prefix="/api/wallet")

from wallet_flow.wallet import routes  # noqa: E402,F401  (registers the routes on bp)
