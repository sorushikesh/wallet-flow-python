"""Every error goes back to the caller as JSON: {"error": "...", "details": [...]}.

Each handler also logs why the request failed, since the access log line only has the status code.
Caller mistakes (4xx) are INFO; failures on our side or the provider's (5xx) are ERROR.
"""

import logging

import httpx
from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException

from wallet_flow.core.exceptions import NotFoundError, ValidationError

log = logging.getLogger(__name__)


def _log_refusal(status: int, message: str, details: list[str] | None = None) -> None:
    level = logging.ERROR if status >= 500 else logging.INFO
    suffix = f" ({'; '.join(details)})" if details else ""
    log.log(level, "%s %s refused with %s: %s%s", request.method, request.path, status, message, suffix)


def register_error_handlers(app: Flask) -> None:
    @app.errorhandler(ValidationError)
    def validation_error(exc: ValidationError):
        _log_refusal(422, str(exc), exc.details)
        return jsonify(error=str(exc), details=exc.details), 422

    @app.errorhandler(NotFoundError)
    def not_found(exc: NotFoundError):
        _log_refusal(404, str(exc))
        return jsonify(error=str(exc)), 404

    @app.errorhandler(httpx.HTTPError)
    def provider_unavailable(exc: httpx.HTTPError):
        # The provider client has already logged the call itself (status, timing, reply body).
        _log_refusal(502, f"wallet provider call failed: {type(exc).__name__}: {exc}")
        return jsonify(error="Wallet provider call failed", details=[str(exc)]), 502

    @app.errorhandler(HTTPException)
    def http_error(exc: HTTPException):
        _log_refusal(exc.code or 500, exc.description or exc.name)
        return jsonify(error=exc.description), exc.code
