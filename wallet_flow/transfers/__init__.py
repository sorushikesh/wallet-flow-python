"""Transfers blueprint: fee quotes, sending, and transfer history."""

from flask import Blueprint

bp = Blueprint("transfers", __name__, url_prefix="/api/transfers")

from wallet_flow.transfers import routes  # noqa: E402,F401  (registers the routes on bp)
