# attribution/strategy_trust_store.py

import json
from collections import defaultdict
from math import tanh
from pathlib import Path

LOG_FILE = Path("logs/strategy_outcomes.jsonl")


class StrategyTrustStore:
    """
    Computes rolling trust scores per (strategy, regime).
    Phase-30 Step-2
    """

    def __init__(self, file_path: Path = LOG_FILE):
        self.file_path = file_path
        self._stats = defaultdict(lambda: {
            "count": 0,
            "wins": 0,
            "total_pnl": 0.0,
        })

        self._load()

    # --------------------------------------------------
    # 📥 LOAD HISTORY
    # --------------------------------------------------
    def _load(self):
        if not self.file_path.exists():
            return

        with open(self.file_path, "r") as f:
            for line in f:
                r = json.loads(line)

                key = (r["strategy"], r["regime"])
                pnl = r.get("pnl_pct", 0.0)

                self._stats[key]["count"] += 1
                self._stats[key]["total_pnl"] += pnl

                if pnl > 0:
                    self._stats[key]["wins"] += 1

    # --------------------------------------------------
    # 🧠 TRUST SCORE
    # --------------------------------------------------
    def get_trust(self, strategy: str, regime: str) -> float:
        key = (strategy, regime)

        s = self._stats.get(key)
        if not s or s["count"] < 5:
            return 0.5  # neutral default

        count = s["count"]
        win_rate = s["wins"] / count
        avg_pnl = s["total_pnl"] / count

        normalized_pnl = tanh(avg_pnl * 2)
        sample_weight = min(count / 30, 1.0)

        trust = (
            win_rate * 0.6 +
            normalized_pnl * 0.3 +
            sample_weight * 0.1
        )

        return round(max(0.0, min(trust, 1.0)), 3)

    # --------------------------------------------------
    # 📊 DEBUG VIEW
    # --------------------------------------------------
    def snapshot(self):
        return {
            f"{k[0]} | {k[1]}": self.get_trust(k[0], k[1])
            for k in self._stats
        }
