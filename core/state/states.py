from enum import Enum, auto


class TradeState(Enum):
    IDLE = auto()
    WAITING = auto()
    VALIDATING = auto()
    EXECUTED = auto()
    ACTIVE = auto()
    ARMED = auto()
    ENTERED = auto()
    EXITED = auto()
    SKIPPED = auto()
    APPROVED = auto()
    BLOCKED = auto()
    COOLDOWN = auto()
