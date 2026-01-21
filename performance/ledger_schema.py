from dataclasses import dataclass
from datetime import datetime


@dataclass
class PerformanceRecord:
    timestamp: str

    symbol: str
    timeframe: str

    strategy: str
    regime: str

    direction: str           # LONG / SHORT
    entry: float
    stop: float
    target: float
    exit_price: float

    rr_planned: float
    rr_realized: float

    pnl: float
    outcome: str             # WIN / LOSS / TIMEOUT

    confidence: float
    trust_score: float | None

    mode: str                # REPLAY / LIVE
