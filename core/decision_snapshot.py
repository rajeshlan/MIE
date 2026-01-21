from dataclasses import dataclass
from typing import Optional


@dataclass
class DecisionSnapshot:
    timestamp: str
    symbol: Optional[str]
    timeframe: Optional[str]
    signal: Optional[str]
    approved: bool
    verdict: str
    confidence: Optional[float]
    setup_grade: Optional[str]
    regime: Optional[str]
    block_reason: Optional[str]
