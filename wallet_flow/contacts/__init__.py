"""Contacts blueprint: saved names and addresses to send to."""

from flask import Blueprint

bp = Blueprint("contacts", __name__, url_prefix="/api/contacts")

from wallet_flow.contacts import routes  # noqa: E402,F401  (registers the routes on bp)
