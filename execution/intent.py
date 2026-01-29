# execution/intent.py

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

