"""HTTP endpoints for the wallet overview and exchange rates."""

from wallet_flow.extensions import get_db, get_provider
from wallet_flow.wallet import bp
from wallet_flow.wallet.repository import BalanceRepository
from wallet_flow.wallet.schemas import overview_json, rates_json
from wallet_flow.wallet.service import WalletService


def _service() -> WalletService:
    return WalletService(get_provider(), BalanceRepository(get_db()["balances"]))


@bp.get("")
def get_wallet():
    return overview_json(_service().overview())


@bp.get("/rates")
def get_rates():
    return rates_json(_service().rates())
