"""Every error goes back to the caller as JSON: {"error": "...", "details": [...]}."""

import httpx
from flask import Flask, jsonify
from werkzeug.exceptions import HTTPException

from wallet_flow.core.exceptions import NotFoundError, ValidationError


def register_error_handlers(app: Flask) -> None:
    @app.errorhandler(ValidationError)
    def validation_error(exc: ValidationError):
        return jsonify(error=str(exc), details=exc.details), 422

    @app.errorhandler(NotFoundError)
    def not_found(exc: NotFoundError):
        return jsonify(error=str(exc)), 404

    @app.errorhandler(httpx.HTTPError)
    def provider_unavailable(exc: httpx.HTTPError):
        return jsonify(error="Wallet provider call failed", details=[str(exc)]), 502

    @app.errorhandler(HTTPException)
    def http_error(exc: HTTPException):
        return jsonify(error=exc.description), exc.code
