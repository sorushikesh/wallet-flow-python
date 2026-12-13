"""wallet-flow-python: a Flask API for a small crypto wallet, with its own ledger in MongoDB."""

from collections.abc import Mapping
from typing import Any

from flask import Flask

from wallet_flow.config import get_config
from wallet_flow.core.error_handlers import register_error_handlers
from wallet_flow.core.logs import init_logging
from wallet_flow.extensions import init_extensions


def create_app(config_name: str | None = None, overrides: Mapping[str, Any] | None = None) -> Flask:
    """Application factory: `flask --app wallet_flow run` finds and calls this.

    config_name picks a class from config.py (default: APP_ENV, else development).
    An optional instance/config.py, then `overrides`, change single settings on top.
    """
    app = Flask(__name__, instance_relative_config=True)
    app.json.sort_keys = False  # keep fields in the order the API defines them
    app.config.from_object(get_config(config_name))
    app.config.from_pyfile("config.py", silent=True)
    if overrides:
        app.config.from_mapping(overrides)

    init_logging(app)
    init_extensions(app)
    register_error_handlers(app)
    register_blueprints(app)

    return app


def register_blueprints(app: Flask) -> None:
    from wallet_flow.contacts import bp as contacts_bp
    from wallet_flow.transfers import bp as transfers_bp
    from wallet_flow.wallet import bp as wallet_bp

    app.register_blueprint(wallet_bp)
    app.register_blueprint(contacts_bp)
    app.register_blueprint(transfers_bp)

    if app.config["SEED_ENDPOINT_ENABLED"]:
        from wallet_flow.dev import bp as dev_bp

        app.register_blueprint(dev_bp)
