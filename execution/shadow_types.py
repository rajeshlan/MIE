# execution/types.py

from enum import Enum
from dataclasses import dataclass

class OrderSide(Enum):
    BUY = "BUY"
    SELL = "SELL"

class PositionStatus(Enum):
    OPEN = "OPEN"
    CLOSED = "CLOSED"

@dataclass
class ExecutionResult:
    filled: bool
    entry_price: float | None
    reason: str | None
