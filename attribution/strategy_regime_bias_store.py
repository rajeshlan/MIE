# attribution/strategy_regime_bias_store.py

from collections import defaultdict
from pathlib import Path
import json


class StrategyRegimeBiasStore:
    """
    Learns performance bias of a strategy per market regime.

    Bias range: [-1.0, +1.0]
    • +ve  → favorable regime
    •  0   → neutral
    • -ve  → historically weak
    """

    def __init__(self, mode="LIVE"):
        self.mode = mode  # LIVE | REPLAY

        self.data = defaultdict(lambda: {
            "count": 0,
            "avg_pnl": 0.0,
            "bias": 0.0,
        })

    # --------------------------------------------------
    # LOAD / SAVE
    # --------------------------------------------------
    @classmethod
    def load(cls, mode="LIVE"):
        filename = (
            "strategy_regime_bias_replay.json"
            if mode == "REPLAY"
            else "strategy_regime_bias_live.json"
        )

        store = cls(mode=mode)
        path = Path(filename)

        if not path.exists():
            return store

        with path.open("r") as f:
            payload = json.load(f)

        store.data.update(payload.get("data", {}))
        return store

    def save(self):
        if self.mode != "REPLAY":
            return

        with Path("strategy_regime_bias_replay.json").open("w") as f:
            json.dump(
                {
                    "data": self.data
                },
                f,
                indent=2,
            )

    # --------------------------------------------------
    # UPDATE FROM OUTCOME
    # --------------------------------------------------
    def update(self, strategy: str, regime: str, pnl: float):
        if self.mode != "REPLAY":
            return

        key = f"{strategy}|{regime}"
        r = self.data[key]

        r["count"] += 1
        r["avg_pnl"] = (
            (r["avg_pnl"] * (r["count"] - 1)) + pnl
        ) / r["count"]

        # squash avg pnl into [-1, 1] bias
        bias = max(min(r["avg_pnl"] / 1000, 1.0), -1.0)
        r["bias"] = round(bias, 3)

    # --------------------------------------------------
    # READ
    # --------------------------------------------------
    def get_bias(self, strategy: str, regime: str):
        key = f"{strategy}|{regime}"
        rec = self.data.get(key)
        if not rec:
            return 0.0
        return rec.get("bias", 0.0)
