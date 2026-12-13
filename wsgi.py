"""Entry point for a production WSGI server, e.g. `gunicorn wsgi:app`."""

from wallet_flow import create_app

app = create_app()
