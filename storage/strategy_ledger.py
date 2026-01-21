import json
from pathlib import Path
from datetime import datetime

LEDGER = Path("performance/strategy_ledger.jsonl")
LEDGER.parent.mkdir(exist_ok=True)

def record_trade(trade: dict, decision: dict):
    payload = {
        "timestamp": datetime.utcnow().isoformat(),
        "symbol": trade["symbol"],
        "strategy": trade["strategy"],
        "regime": trade["regime"],
        "rr": trade["rr"],
        "pnl": trade["pnl"],
        "result": trade["state"],
        "confidence": decision.get("confidence"),
    }

    with LEDGER.open("a") as f:
        f.write(json.dumps(payload) + "\n")
