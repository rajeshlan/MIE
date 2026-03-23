# learning/shadow_learner.py

import json
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock

# --------------------------------------------------
# 🧪 SHADOW RESULT SCHEMA
# --------------------------------------------------
@dataclass
class ShadowLearningResult:
    strategy: str
    regime: str
    confidence: float
    pnl: float
    suggested_trust_delta: float
    direction: str
    symbol: str

class ShadowLearner:
    """
    PHASE-146 — SHADOW LEARNING ENGINE
    
    Computes hypothetical trust deltas based on PnL outcomes.
    Fixes the 'Shadow = 0' bug by providing a clear 'process' entry point.
    """

    def __init__(
        self,
        max_delta: float = 0.05,
        path: Path = Path("telemetry/shadow_learning.json"),
    ):
        self.max_delta = max_delta
        self.path = path
        self._lock = Lock()
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def evaluate(self, decision: dict, pnl: float) -> ShadowLearningResult:
        """
        Calculates how much we SHOULD have trusted this strategy 
        based on the final PnL result.
        """
        confidence = decision.get("confidence", 0.0)
        strategy = decision.get("strategy", "UNKNOWN")
        regime = decision.get("regime")
        symbol = decision.get("symbol", "GLOBAL")

        # Logic: If profitable, we want to increase trust proportional to confidence.
        # If loss, we penalize trust.
        if pnl > 0:
            delta = min(self.max_delta, confidence * 0.01)
            direction = "UP"
        else:
            # Stricter penalty for losses to ensure survival
            delta = -min(self.max_delta, max(0.01, confidence * 0.015))
            direction = "DOWN"

        return ShadowLearningResult(
            strategy=strategy,
            regime=str(regime),
            confidence=round(confidence, 4),
            pnl=round(pnl, 4),
            suggested_trust_delta=round(delta, 4),
            direction=direction,
            symbol=symbol
        )

    def process(self, decision: dict, pnl: float):
        """
        🎯 TARGET FIX: Call this method when a trade finishes.
        It evaluates the outcome and records it to the shadow ledger.
        """
        if not decision:
            return

        result = self.evaluate(decision, pnl)
        self.record(result)
        print(f"👻 [SHADOW] {result.symbol} | {result.direction} delta: {result.suggested_trust_delta}")

    def record(self, result: ShadowLearningResult):
        """
        Persists the shadow result to JSON with thread safety.
        """
        with self._lock:
            payload = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                **asdict(result),
            }

            data = []
            if self.path.exists():
                try:
                    data = json.loads(self.path.read_text())
                    # Keep only the last 500 shadow entries to prevent file bloat
                    if isinstance(data, list):
                        data = data[-500:] 
                    else:
                        data = []
                except (json.JSONDecodeError, Exception):
                    data = []

            data.append(payload)
            self.path.write_text(json.dumps(data, indent=2))
