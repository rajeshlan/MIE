# execution/intent.py

from datetime import datetime
from typing import Optional
import logging

logger = logging.getLogger("MIE")

class ExecutionIntent:
    """
    The bridge between Strategy Logic and Execution Reality.
    
    ✔ Validates price integrity (Entry/SL/TP).
    ✔ Checks strategy metadata (Timeframe/RR).
    ✔ Verifies decision weights (Confidence/Trust).
    """
    def __init__(
        self,
        *,
        symbol: str,
        timeframe: str = None,
        side: str,
        entry: float,
        stop: float,
        target: float,
        rr: Optional[float] = None,
        strategy: str,
        regime: str,
        confidence: float,
        trust_score: Optional[float] = 1.0,
        reason: str = "Technical Signal",
        mode: str,
        leverage: int = 3,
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
        self.leverage = leverage

        # 🔍 Validation state
        self.is_valid = True
        self.validation_reason = None
        
        # 🟢 Approval state (Used by AlertRouter to filter IDLE signals)
        self.approved = False 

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
            return self._invalidate("timeframe missing from intent")

        # ----------------------------------------
        # FIX: Compute RR if missing
        # ----------------------------------------
        if self.rr is None and self.entry and self.stop and self.target:
            try:
                risk = abs(self.entry - self.stop)
                reward = abs(self.target - self.entry)
                if risk > 0:
                    self.rr = reward / risk
                    print(f"✅ RR AUTO-COMPUTED: {self.rr:.2f}")
            except Exception as e:
                print(f"❌ RR CALC ERROR: {e}")

        # Final validation
        if self.rr is None or self.rr <= 0:
            return self._invalidate("risk/reward ratio is invalid")

        # --------------------------------------------------
        # 🚦 3. DECISION WEIGHTS (CONFIDENCE GATE)
        # --------------------------------------------------
        # 🔥 FIX: Added null check and confidence floor check
        CONFIDENCE_FLOOR = 0.5  # Example threshold: Adjust based on strategy needs
        
        if self.confidence is None or self.confidence < CONFIDENCE_FLOOR:
            return self._invalidate(f"confidence score ({self.confidence}) below floor ({CONFIDENCE_FLOOR})")

        # If we reached here, the intent is technically sound
        self.approved = True

    def _invalidate(self, reason: str):
        """Sets invalid state and logs the failure."""
        self.is_valid = False
        self.approved = False
        self.validation_reason = reason
        logger.warning(f"⚠️ INTENT INVALID | {self.symbol} | Reason: {reason}")

    def to_dict(self):
        """Standardizes intent for JSON logging/telemetry/AlertRouter."""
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
            "is_valid": self.is_valid,
            "approved": self.approved,  # ✅ CRITICAL: Router uses this to drop signals
            "reason": self.reason if self.is_valid else self.validation_reason
        }