"""The seed the tests start from: the same body as "Seed wallet" in the Postman collection."""

RAVI = "0xa4c123b1612dd272d1371c17149d439536b3216f"  # ETH
MEERA = "bc1qkpak28lrdjg0eel92ue3gm36kcwf9tfwwqltsj"  # BTC

SEED = {
    "balances": {"BTC": "100.25", "ETH": "20"},
    "contacts": [
        {"name": "Ravi", "address": RAVI, "currency": "ETH"},
        {"name": "Meera", "address": MEERA, "currency": "BTC"},
        {"name": "Corner Cafe", "address": "0xdaeeb975729fae923d5a4fd12aabfe228f219e9c", "currency": "ETH"},
    ],
}
