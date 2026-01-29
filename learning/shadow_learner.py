from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import json


@dataclass
class ShadowLearningResult:
    strategy: str
    regime: str
    confidence: float
    pnl: float
    suggested_trust_delta: float
    direction: str


class ShadowLearner:
    """
    PHASE-146
    Computes hypothetical learning deltas without mutating state.
    """

    def __init__(
        self,
        max_delta: float,
        path: Path = Path("telemetry/shadow_learning.json"),
    ):
        self.max_delta = max_delta
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def evaluate(self, *, decision: dict, pnl: float) -> ShadowLearningResult:
        confidence = decision.get("confidence", 0.0)
        strategy = decision.get("strategy")
        regime = decision.get("regime")

        if pnl > 0:
            delta = min(self.max_delta, confidence * 0.01)
            direction = "UP"
        else:
            delta = -min(self.max_delta, max(0.01, confidence * 0.01))
            direction = "DOWN"

        return ShadowLearningResult(
            strategy=strategy,
            regime=str(regime),
            confidence=confidence,
            pnl=pnl,
            suggested_trust_delta=round(delta, 4),
            direction=direction,
        )

    def record(self, result: ShadowLearningResult):
        payload = {
            "timestamp": datetime.utcnow().isoformat(),
            **result.__dict__,
        }

        if self.path.exists():
            try:
                data = json.loads(self.path.read_text())
            except Exception:
                data = []
        else:
            data = []

        data.append(payload)
        self.path.write_text(json.dumps(data, indent=2))
