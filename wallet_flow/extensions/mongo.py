"""MongoDB access: one client per app, shared across requests."""

from flask import Flask, current_app
from pymongo import MongoClient
from pymongo.database import Database


def init_app(app: Flask) -> None:
    # Tests pass a mongomock client in MONGO_CLIENT; otherwise connect to MONGODB_URI (lazily).
    app.extensions["mongo"] = app.config.get("MONGO_CLIENT") or MongoClient(app.config["MONGODB_URI"], tz_aware=True)


def get_db() -> Database:
    return current_app.extensions["mongo"][current_app.config["MONGODB_DB"]]
