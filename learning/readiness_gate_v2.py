from pathlib import Path
from datetime import datetime
import json


class LearningReadinessGateV2:
    """
    PHASE-149
    Stability-aware learning gate (read-only).
    """

    MIN_TRADES = 10
    MIN_STABLE_PAIRS = 1

    def __init__(
        self,
        *,
        drift_stability_path: Path,
        starvation: bool,
        trade_count: int,
        out: Path = Path("telemetry/learning_readiness.json"),
    ):
        self.drift_stability_path = drift_stability_path
        self.starvation = starvation
        self.trade_count = trade_count
        self.out = out
        self.out.parent.mkdir(parents=True, exist_ok=True)

    def evaluate(self) -> dict:
        if self.starvation:
            return self._deny("Market starvation active")

        if self.trade_count < self.MIN_TRADES:
            return self._deny("Insufficient trade history")

        stable_pairs = self._count_stable_pairs()
        if stable_pairs < self.MIN_STABLE_PAIRS:
            return self._deny("No STABLE strategy/regime pairs")

        return self._allow(stable_pairs)

    def _count_stable_pairs(self) -> int:
        if not self.drift_stability_path.exists():
            return 0

        try:
            data = json.loads(self.drift_stability_path.read_text())
        except Exception:
            return 0

        return sum(1 for d in data if d.get("classification") == "STABLE")

    def _deny(self, reason: str) -> dict:
        payload = {
            "timestamp": datetime.utcnow().isoformat(),
            "allowed": False,
            "reason": reason,
            "details": {
                "starvation": self.starvation,
                "trades_seen": self.trade_count,
                "stable_pairs": self._count_stable_pairs(),
                "min_required": self.MIN_STABLE_PAIRS,
            },
        }
        self._persist(payload)
        return payload

    def _allow(self, stable_pairs: int) -> dict:
        payload = {
            "timestamp": datetime.utcnow().isoformat(),
            "allowed": True,
            "reason": "Learning permitted",
            "details": {
                "starvation": self.starvation,
                "trades_seen": self.trade_count,
                "stable_pairs": stable_pairs,
            },
        }
        self._persist(payload)
        return payload

    def _persist(self, payload: dict):
        self.out.write_text(json.dumps(payload, indent=2))
