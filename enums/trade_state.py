from enum import Enum, auto

class TradeState(Enum):
    NO_SIGNAL = auto()
    WAITING = auto()
    CONFIRMED = auto()
    REJECTED = auto()
    APPROVED = auto()
