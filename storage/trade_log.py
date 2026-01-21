# storage/trade_log.py

import json
from pathlib import Path

DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)


def _trade_log_path(mode: str):
    suffix = "live" if mode.startswith("LIVE") else "replay"
    return DATA_DIR / f"trade_log_{suffix}.json"


def load_trade_log(mode: str):
    """
    Returns list of closed trades for attribution.
    """
    path = _trade_log_path(mode)

    if not path.exists():
        return []

    with open(path, "r") as f:
        return json.load(f)


def append_trade(trade: dict, mode: str):
    """
    Called when a trade is CLOSED.
    """
    path = _trade_log_path(mode)

    trades = []
    if path.exists():
        with open(path, "r") as f:
            trades = json.load(f)

    trades.append(trade)

    with open(path, "w") as f:
        json.dump(trades, f, indent=2)
