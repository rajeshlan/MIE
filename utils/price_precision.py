# utils/price_precision.py

from functools import lru_cache

PRECISION_MAP = {
    "BTC": 1,
    "ETH": 2,
    "SOL": 2,
    "BNB": 2,
    "XRP": 4,
    "DOGE": 5,
    "DEFAULT": 4,
}


@lru_cache(maxsize=128)
def get_precision(symbol: str) -> int:
    symbol = symbol.upper()
    for key in PRECISION_MAP:
        if key != "DEFAULT" and key in symbol:
            return PRECISION_MAP[key]
    return PRECISION_MAP["DEFAULT"]


def round_price(symbol: str, price: float) -> float:
    return round(price, get_precision(symbol))


def format_price(symbol: str, price: float) -> str:
    return f"{price:.{get_precision(symbol)}f}"