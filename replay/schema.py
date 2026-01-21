from dataclasses import dataclass
from typing import List, Optional

@dataclass
class ReplayDecision:
    timestamp: str
    symbol: str
    timeframe: str
    signal: Optional[str]
    verdict: str
    setup_grade: str
    confidence: Optional[float]
    notes: List[str]
