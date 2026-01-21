from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Optional

from core.state.states import TradeState


@dataclass
class SignalMemory:
    last_state: TradeState = TradeState.IDLE
    last_signal: Optional[str] = None
    last_updated: Optional[datetime] = None

    rejection_count: int = 0
    cooldown_until: Optional[datetime] = None

    def is_in_cooldown(self) -> bool:
        if self.cooldown_until is None:
            return False
        return datetime.utcnow() < self.cooldown_until

    def enter_cooldown(self, minutes: int = 30):
        self.cooldown_until = datetime.utcnow() + timedelta(minutes=minutes)
        self.last_state = TradeState.COOLDOWN

    def register_block(self):
        self.rejection_count += 1
        self.last_state = TradeState.BLOCKED
        self.last_updated = datetime.utcnow()

    def register_approval(self, signal: str):
        self.last_signal = signal
        self.last_state = TradeState.APPROVED
        self.rejection_count = 0
        self.cooldown_until = None
        self.last_updated = datetime.utcnow()

    def reset(self):
        self.last_state = TradeState.IDLE
        self.last_signal = None
        self.rejection_count = 0
        self.cooldown_until = None
        self.last_updated = datetime.utcnow()
