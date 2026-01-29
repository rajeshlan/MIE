# execution/capital/correlation_buckets.py

BTC_BUCKET = {
    "BTCUSDT",
}

ETH_BUCKET = {
    "ETHUSDT",
}

# Everything else falls here
ALT_BUCKET = "ALT"


def get_bucket(symbol: str) -> str:
    if symbol in BTC_BUCKET:
        return "BTC"
    if symbol in ETH_BUCKET:
        return "ETH"
    return "ALT"
