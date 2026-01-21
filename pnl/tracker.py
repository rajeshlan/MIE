class PnLTracker:
    def __init__(self, starting_balance: float = 10000):
        self.balance = starting_balance
        self.trades = []

    def register_trade(self, position):
        if position.pnl is None:
            return

        self.balance += position.pnl
        self.trades.append(position)

    def summary(self):
        wins = [t for t in self.trades if t.pnl > 0]
        losses = [t for t in self.trades if t.pnl <= 0]

        return {
            "balance": round(self.balance, 2),
            "total_trades": len(self.trades),
            "wins": len(wins),
            "losses": len(losses),
        }
