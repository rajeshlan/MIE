from datetime import datetime
from typing import Optional


class ExecutionIntent:
    def __init__(
        self,
        *,
        symbol: str,
        timeframe: str,
        side: str,
        entry: float,
        stop: float,
        target: float,
        rr: float,
        strategy: str,
        regime: str,
        confidence: float,
        trust_score: Optional[float],
        reason: str,
        mode: str,
    ):
        self.symbol = symbol
        self.timeframe = timeframe
        self.side = side
        self.entry = entry
        self.stop = stop
        self.target = target
        self.rr = rr
        self.strategy = strategy
        self.regime = regime
        self.confidence = confidence
        self.trust_score = trust_score
        self.reason = reason
        self.mode = mode

        # 🔍 Validation state
        self.is_valid = True
        self.validation_reason = None

        self._validate()

    # --------------------------------------------------
    # 🧠 VALIDATION LAYER
    # --------------------------------------------------
    def _validate(self):
        if self.entry is None:
            self._invalidate("entry is None")
            return

        if self.stop is None:
            self._invalidate("stop is None")
            return

        if self.target is None:
            self._invalidate("target is None")
            return

        if self.rr is None or self.rr <= 0:
            self._invalidate("invalid rr")
            return

        if self.confidence is None:
            self._invalidate("confidence missing")
            return

    def _invalidate(self, reason: str):
        self.is_valid = False
        self.validation_reason = reason
