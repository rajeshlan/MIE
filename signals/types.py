# signals/types.py

from dataclasses import dataclass
from typing import Literal


SignalType = Literal["BUY", "SELL", "HOLD"]


@dataclass
class Signal:
    signal: SignalType
    confidence: float
    reason: str
