"""App-wide resources, one per app: the MongoDB client and the wallet provider client."""

from flask import Flask

from wallet_flow.extensions import mongo, provider
from wallet_flow.extensions.mongo import get_db
from wallet_flow.extensions.provider import get_provider

__all__ = ["get_db", "get_provider", "init_extensions"]


def init_extensions(app: Flask) -> None:
    mongo.init_app(app)
    provider.init_app(app)
