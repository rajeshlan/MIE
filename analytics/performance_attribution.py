# analytics/performance_attribution.py

from collections import defaultdict
from pathlib import Path
import json
from datetime import datetime

DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)

OUT_FILE = DATA_DIR / "performance_attribution.json"


def compute_performance_attribution(trade_log: list[dict]):
    """
    Groups PnL by strategy + regime.
    """

    buckets = defaultdict(lambda: {
        "trades": 0,
        "wins": 0,
        "losses": 0,
        "total_pnl": 0.0,
    })

    for t in trade_log:
        strategy = t.get("strategy")
        regime = t.get("regime")
        pnl = t.get("pnl", 0)

        if not strategy or not regime:
            continue

        key = f"{strategy}::{regime}"
        b = buckets[key]

        b["trades"] += 1
        b["total_pnl"] += pnl

        if pnl > 0:
            b["wins"] += 1
        elif pnl < 0:
            b["losses"] += 1

    # finalize metrics
    results = {}
    for key, b in buckets.items():
        trades = b["trades"]
        win_rate = b["wins"] / trades if trades else 0

        results[key] = {
            "trades": trades,
            "wins": b["wins"],
            "losses": b["losses"],
            "win_rate": round(win_rate, 3),
            "total_pnl": round(b["total_pnl"], 2),
        }

    return results


def save_performance_attribution(data: dict):
    payload = {
        "generated_at": datetime.utcnow().isoformat(),
        "strategies": data,
    }

    with open(OUT_FILE, "w") as f:
        json.dump(payload, f, indent=2)
