# analytics/strategy_ledger.py

import json
import os
from datetime import datetime

LEDGER_PATH = "data/strategy_ledger.jsonl"


def log_strategy_decision(
    *,
    symbol: str,
    timeframe: str,
    strategy: str,
    regime: str | None,
    confidence: float | None,
    verdict: str,
    reason: str | None = None,
    extra: dict | None = None,
):
    os.makedirs(os.path.dirname(LEDGER_PATH), exist_ok=True)

    record = {
        "timestamp": datetime.utcnow().isoformat(),
        "symbol": symbol,
        "timeframe": timeframe,
        "strategy": strategy,
        "regime": str(regime),
        "confidence": confidence,
        "verdict": verdict,      # APPROVE | WAIT | BLOCK
        "reason": reason,        # human-readable
    }

    if extra:
        record.update(extra)

    with open(LEDGER_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")
