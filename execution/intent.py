# execution/intent.py

from datetime import datetime
from typing import Optional
import logging

logger = logging.getLogger("MIE")

class ExecutionIntent:
    def __init__(
        self,
        *,
        symbol: str,
        timeframe: str = None,  # ✅ FIX: Explicitly added timeframe to constructor
        side: str,
        entry: float,
        stop: float,
        target: float,
        rr: float,
        strategy: str,
        regime: str,
        confidence: float,
        trust_score: Optional[float] = 1.0,
        reason: str = "Technical Signal",
        mode: str,
        leverage: int = 3,
    ):
        self.symbol = symbol
        self.timeframe = timeframe  # ✅ FIX: Mapping timeframe to instance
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
        self.leverage = leverage

        # 🔍 Validation state
        self.is_valid = True
        self.validation_reason = None

        self._validate()

    # --------------------------------------------------
    # 🧠 VALIDATION LAYER
    # --------------------------------------------------
    def _validate(self):
        """
        Ensures the intent is mathematically and logically sound 
        before it touches the execution router.
        """
        # 1. Price Integrity
        if self.entry is None or self.entry <= 0:
            return self._invalidate("entry price is null or zero")

        if self.stop is None or self.stop <= 0:
            return self._invalidate("stop price is null or zero")

        if self.target is None or self.target <= 0:
            return self._invalidate("target price is null or zero")

        # 2. Strategy Metadata
        if not self.timeframe:
            # ✅ CRITICAL: Flagging missing timeframe as a validation failure
            return self._invalidate("timeframe missing from intent")

        if self.rr is None or self.rr <= 0:
            return self._invalidate("risk/reward ratio is invalid")

        # 3. Decision Weights
        if self.confidence is None or self.confidence < 0:
            return self._invalidate("confidence weight missing")

    def _invalidate(self, reason: str):
        """Sets invalid state and logs the failure."""
        self.is_valid = False
        self.validation_reason = reason
        logger.warning(f"⚠️ INTENT INVALID | {self.symbol} | Reason: {reason}")

    def to_dict(self):
        """Standardizes intent for JSON logging/telemetry."""
        return {
            "symbol": self.symbol,
            "timeframe": self.timeframe,
            "side": self.side,
            "entry": self.entry,
            "stop": self.stop,
            "target": self.target,
            "strategy": self.strategy,
            "confidence": self.confidence,
            "mode": self.mode,
            "is_valid": self.is_valid
        }
