# analytics/signal_outcomes.py

import json
from pathlib import Path
from datetime import datetime

OUTCOME_FILE = Path("logs/signal_outcomes.jsonl")

OUTCOME_FILE.parent.mkdir(exist_ok=True)


def log_signal_outcome(
    symbol: str,
    strategy: str,
    regime: str,
    direction: str,
    confidence: float,
    entry_price: float,
    future_price: float,
    horizon: int,
):
    """
    Logs outcome of a signal after N bars
    """

    pnl_pct = (
        (future_price - entry_price) / entry_price
        if direction == "BUY"
        else (entry_price - future_price) / entry_price
    )

    record = {
        "timestamp": datetime.utcnow().isoformat(),
        "symbol": symbol,
        "strategy": strategy,
        "regime": str(regime),
        "direction": direction,
        "confidence": confidence,
        "horizon": horizon,
        "entry_price": entry_price,
        "future_price": future_price,
        "pnl_pct": round(pnl_pct, 6),
    }

    with open(OUTCOME_FILE, "a") as f:
        f.write(json.dumps(record) + "\n")
