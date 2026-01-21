from dataclasses import dataclass
from execution.shadow_types import OrderSide, PositionStatus

@dataclass
class Position:
    symbol: str
    side: OrderSide
    entry: float
    stop_loss: float
    take_profit: float
    size: float

    status: PositionStatus = PositionStatus.OPEN
    exit_price: float | None = None
    pnl: float | None = None

    def close(self, price: float):
        self.exit_price = price
        self.status = PositionStatus.CLOSED

        if self.side == OrderSide.BUY:
            self.pnl = (price - self.entry) * self.size
        else:
            self.pnl = (self.entry - price) * self.size
