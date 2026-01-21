from dataclasses import dataclass
from typing import Optional, List


@dataclass
class SymbolScanResult:
    symbol: str
    verdict: str
    confidence: Optional[float]
    setup_grade: Optional[str]
    regime: Optional[str]
    score: float
    notes: List[str]
