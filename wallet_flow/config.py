"""App settings, one class per environment.

Values come from environment variables (or a .env file, which `flask run` loads), with
defaults for local runs. APP_ENV picks the class: development (default), testing or production.
"""

import os


class Config:
    """Settings shared by every environment."""

    TESTING = False
    # POST /api/dev/seed wipes the ledger, so production leaves it out.
    SEED_ENDPOINT_ENABLED = True
    PROVIDER_URL = os.getenv("PROVIDER_URL", "https://crypto-wallet-server.mock.beeceptor.com")
    PROVIDER_USERNAME = os.getenv("PROVIDER_USERNAME", "demo")
    PROVIDER_PASSWORD = os.getenv("PROVIDER_PASSWORD", "demo-password")
    MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
    MONGODB_DB = os.getenv("MONGODB_DB", "wallet_flow")


class DevelopmentConfig(Config):
    pass


class TestingConfig(Config):
    """Tests also pass MONGO_CLIENT and PROVIDER_HTTP_CLIENT to create_app, so nothing goes over the network."""

    TESTING = True
    MONGODB_DB = "wallet_flow_test"


class ProductionConfig(Config):
    SEED_ENDPOINT_ENABLED = False


CONFIGS: dict[str, type[Config]] = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}


def get_config(name: str | None = None) -> type[Config]:
    name = name or os.getenv("APP_ENV", "development")
    try:
        return CONFIGS[name]
    except KeyError:
        raise ValueError(f"Unknown APP_ENV {name!r}; use one of {', '.join(CONFIGS)}") from None
