"""Shared fixtures: a Flask app wired to mongomock and the fake provider, seeded like POST /api/dev/seed."""

import httpx
import mongomock
import pytest

from tests.support.data import SEED
from tests.support.fake_provider import RecordingTransport
from wallet_flow import create_app
from wallet_flow.dev.schemas import SeedRequest
from wallet_flow.dev.service import reset_ledger
from wallet_flow.extensions import get_db


@pytest.fixture
def make_app():
    """Build a seeded test app whose provider calls go through `transport`."""

    def build(transport: httpx.MockTransport):
        app = create_app(
            "testing",
            {
                "MONGO_CLIENT": mongomock.MongoClient(tz_aware=True),
                "PROVIDER_HTTP_CLIENT": httpx.Client(transport=transport),
            },
        )
        with app.app_context():
            reset_ledger(get_db(), SeedRequest.from_dict(SEED))
        return app

    return build


@pytest.fixture
def provider_transport():
    return RecordingTransport()


@pytest.fixture
def app(make_app, provider_transport):
    return make_app(provider_transport)


@pytest.fixture
def client(app):
    return app.test_client()
