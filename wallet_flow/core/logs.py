"""Logging: one handler on the app's logger, a request id on every line, and an access log line per request.

Every module logs with logging.getLogger(__name__), so its logger sits under "wallet_flow"
(the app's own logger) and uses the handler set up here. LOG_LEVEL sets how much is written.
"""

import logging
import re
import time
import uuid

from flask import Flask, g, has_request_context, request

LOG_FORMAT = "%(asctime)s %(levelname)s [%(request_id)s] %(name)s: %(message)s"
REQUEST_ID_HEADER = "X-Request-ID"
# A caller's id goes into every log line, so only short ids of safe characters are kept:
# no line breaks to forge log lines with, and no huge ids to flood the log with.
_VALID_REQUEST_ID = re.compile(r"[A-Za-z0-9._:-]{1,64}")
_HANDLER_NAME = "wallet_flow"


class RequestIdFilter(logging.Filter):
    """Adds the current request's id to each record, or "-" outside a request."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = g.get("request_id", "-") if has_request_context() else "-"
        return True


def init_logging(app: Flask) -> None:
    """Call before anything reads app.logger, so Flask doesn't add its own default handler."""
    logger = logging.getLogger(app.import_name)
    # create_app can run more than once in a process (tests do), so replace our handler instead of adding another.
    for handler in [h for h in logger.handlers if h.get_name() == _HANDLER_NAME]:
        logger.removeHandler(handler)

    handler = logging.StreamHandler()
    handler.set_name(_HANDLER_NAME)
    handler.setFormatter(logging.Formatter(LOG_FORMAT))
    handler.addFilter(RequestIdFilter())
    logger.addHandler(handler)
    logger.setLevel(app.config["LOG_LEVEL"])
    logger.debug("Logging set up at level %s", logging.getLevelName(logger.level))

    _register_request_logging(app)


def _request_id_from(header: str | None) -> str:
    """The caller's id when it is safe to log, else a new one."""
    return header if header and _VALID_REQUEST_ID.fullmatch(header) else uuid.uuid4().hex


def _register_request_logging(app: Flask) -> None:
    access = logging.getLogger(f"{app.import_name}.access")

    @app.before_request
    def start_request() -> None:
        # Reuse the caller's id when it sends one, so a request can be followed across services.
        sent = request.headers.get(REQUEST_ID_HEADER)
        g.request_id = _request_id_from(sent)
        g.request_started = time.perf_counter()
        if sent and sent != g.request_id:
            # Logged with the new id, and without the rejected value: that is what made it unsafe.
            access.warning("Ignored an invalid %s header (%d chars)", REQUEST_ID_HEADER, len(sent))

    @app.after_request
    def log_request(response):
        elapsed_ms = (time.perf_counter() - g.get("request_started", time.perf_counter())) * 1000
        level = logging.ERROR if response.status_code >= 500 else logging.INFO
        access.log(level, "%s %s -> %s in %.1f ms", request.method, request.path, response.status_code, elapsed_ms)
        response.headers[REQUEST_ID_HEADER] = g.get("request_id", "-")
        return response
