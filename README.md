# wallet-flow-python

A small crypto wallet API in Flask, built for learning. It shows your BTC and ETH and what they're worth, saves contacts, quotes the fee before a transfer, and keeps a history of every transfer. The provider is the free [Beeceptor crypto wallet sandbox](https://app.beeceptor.com/virtual-sandbox/crypto-wallet-server). Its replies are fixed samples, so the app keeps its own ledger in MongoDB. All data is made up.

**Learning notes:** [ai-engineering-python](https://github.com/<you>/ai-engineering-python); each `topic-NN` tag here matches a topic there. · **UI:** [wallet-flow-ui](https://github.com/<you>/wallet-flow-ui) · **Spring AI version:** [wallet-flow-java](https://github.com/<you>/wallet-flow-java)

## Features

- **Wallet:** balance per coin, its USD value and the total.
- **Contacts:** save a name, coin and address. The address format is checked.
- **Quote:** fee, USD value and balances after a transfer. Nothing is sent.
- **Send:** only when the coin is BTC or ETH, the address fits the coin, the amount is above 0, and the funds cover the amount and the fee. The fee can be charged in a different coin.
- **History:** every transfer, newest first, with its fee, USD value and note.
- **Errors:** JSON with a reason. If the provider fails, nothing changes.

```mermaid
flowchart LR
    A[Transfer request] --> B{Coin and address OK?}
    B -- no --> X[422 with reason]
    B -- yes --> C[Quote: fee, USD, balances after]
    C --> D{Enough funds?}
    D -- no --> Y[422 with shortfall]
    D -- yes --> E[Send via provider]
    E --> F[Balances updated, transfer recorded]
```

**Example:** the wallet starts with 100.25 BTC and 20 ETH. You send Ravi 0.2 ETH. The quote shows $513.58 and a fee of 0.0005 BTC. After sending, you have 19.8 ETH and 100.2495 BTC.

**Planned:** AI features from the learning topics, such as a chat assistant that drafts transfers, an MCP server, agents that need your approval before they send, and tracing and evals. The AI code calls the existing services and never sends without your approval.

**Out of scope:** real wallets, keys or blockchains, user accounts, and coins other than BTC and ETH.

## Run it

```bash
uv sync
docker compose up -d          # MongoDB on localhost:27017
uv run flask run              # http://127.0.0.1:5000
```

The ledger starts empty. Run "Seed wallet" from the [Postman collection](#api) to load opening balances and contacts, then try:

```bash
curl -s localhost:5000/api/wallet
curl -s -X POST localhost:5000/api/transfers -H "Content-Type: application/json" \
  -d '{"to_address": "0xa4c123b1612dd272d1371c17149d439536b3216f", "amount": "0.2", "currency": "ETH", "note": "Dinner"}'
```

To change the settings, copy `.env` to `.env`. It has `APP_ENV`, the provider URL and login, and the MongoDB URI and database name.

Logs go to stderr, one line per request plus transfers, ledger resets and provider failures, each tagged with the request id. The response carries the same id in `X-Request-ID` (a caller's own `X-Request-ID` is kept). Set `LOG_LEVEL=DEBUG` to also log every provider call with its result. Provider errors are logged with the start of the provider's reply, and calls slower than `PROVIDER_SLOW_CALL_MS` (default 2000) as warnings. Provider passwords and tokens are never logged.

## API

| Method and path | Does |
|---|---|
| `GET /api/wallet` | Balances, USD values and total |
| `GET /api/wallet/rates` | USD price per coin |
| `GET /api/contacts` | List contacts |
| `POST /api/contacts` | Save a contact `{name, address, currency}` |
| `DELETE /api/contacts/{name}` | Remove a contact |
| `POST /api/transfers/quote` | Quote a transfer `{to_address, amount, currency, note?}` |
| `POST /api/transfers` | Send a transfer (same body) |
| `GET /api/transfers?limit=20` | Transfers, newest first |
| `GET /api/transfers/{id}` | One transfer |
| `POST /api/dev/seed` | Reset the ledger to the given balances and contacts (not in production) |

Amounts are strings. Errors look like `{"error": "...", "details": [...]}`, with status 400 (bad body), 404, 422 (failed checks) or 502 (provider failed).

**Postman:** import [postman/wallet-flow.postman_collection.json](postman/wallet-flow.postman_collection.json). It has every endpoint plus the error cases, with a status check on each request. Run it top to bottom: the first request, "Seed wallet", resets the ledger to 100.25 BTC, 20 ETH and three contacts. Sending a transfer saves its id for "Get transfer".

## Code layout

```
wallet_flow/
├── __init__.py    # create_app()
├── config.py      # settings per APP_ENV
├── core/          # errors, money helpers, address checks
├── clients/       # HTTP client for the sandbox
├── extensions/    # MongoDB and provider client, one per app
├── dev/           # POST /api/dev/seed, not in production
└── wallet/ contacts/ transfers/   # blueprints: routes → service → repository
tests/             # pytest, offline (mongomock + fake provider)
```

## Tests

```bash
uv run pytest
uv run ruff check .
```
