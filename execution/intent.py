# execution/intent.py

from datetime import datetime
from typing import Optional


class ExecutionIntent:
    """
    A human-readable, execution-ready trade proposal.
    NO execution happens here.
    """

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
        self.created_at = datetime.utcnow().isoformat()

    def to_dict(self) -> dict:
        return {
            "symbol": self.symbol,
            "timeframe": self.timeframe,
            "side": self.side,
            "entry": self.entry,
            "stop": self.stop,
            "target": self.target,
            "rr": self.rr,
            "strategy": self.strategy,
            "regime": self.regime,
            "confidence": self.confidence,
            "trust_score": self.trust_score,
            "reason": self.reason,
            "mode": self.mode,
            "created_at": self.created_at,
        }
