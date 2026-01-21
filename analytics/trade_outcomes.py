# analytics/trade_outcomes.py

import json
from pathlib import Path


def log_trade_outcome(
    *,
    symbol: str,
    timeframe: str,
    strategy: str,
    regime: str,
    entry: float,
    stop: float,
    target: float,
    exit_price: float,
    pnl: float,          # ✅ PROVIDED BY CALLER
    outcome: str,        # "WIN" | "LOSS" | "TIMEOUT" | "BREAKEVEN"
    rr: float,
    closed_at: str,
):
    """
    Canonical trade outcome logger.
    PnL is passed in directly (no computation here).
    """

    data_dir = Path("data")
    data_dir.mkdir(exist_ok=True)

    record = {
        "timestamp": closed_at,
        "symbol": symbol,
        "timeframe": timeframe,
        "strategy": strategy,
        "regime": regime,
        "entry": entry,
        "stop": stop,
        "target": target,
        "exit_price": exit_price,
        "pnl": pnl,       # ✅ STORED AS-IS
        "rr": rr,
        "outcome": outcome,
    }

    with open(data_dir / "trade_outcomes.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")
