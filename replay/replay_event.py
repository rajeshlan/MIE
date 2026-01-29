# replay/replay_event.py

from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class ReplayEvent:
    ts: datetime
    symbol: str
    price: float
    event: str  # ENTRY | HOLD | EXIT
    reason: Optional[str] = None
    pnl: Optional[float] = None
