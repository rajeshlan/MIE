# replay/replay_portfolio.py

from collections import Counter
from statistics import mean


class ReplayPortfolio:
    """
    PHASE-131 — Portfolio-level replay aggregation
    Pure analytics. No execution. No mutation.
    """

    def __init__(self):
        self.trades = []

    def add(self, trade_summary: dict):
        """
        Accepts output from ReplaySummary.summarize_trade()
        """
        self.trades.append(trade_summary)

    def summary(self):
        if not self.trades:
            return {}

        pnl = [t["pnl"] for t in self.trades]
        wins = [p for p in pnl if p > 0]
        losses = [p for p in pnl if p <= 0]

        exit_reasons = Counter(t["exit_reason"] for t in self.trades)
        symbols = Counter(t["symbol"] for t in self.trades)

        return {
            "total_trades": len(self.trades),
            "total_pnl": round(sum(pnl), 2),
            "win_rate": round(len(wins) / len(self.trades), 3),
            "avg_win": round(mean(wins), 2) if wins else 0.0,
            "avg_loss": round(mean(losses), 2) if losses else 0.0,
            "expectancy": round(mean(pnl), 2),
            "avg_mfe": round(mean(t["mfe"] for t in self.trades), 2),
            "avg_mae": round(mean(t["mae"] for t in self.trades), 2),
            "avg_bars_held": round(mean(t["bars_held"] for t in self.trades), 2),
            "exit_distribution": dict(exit_reasons),
            "symbol_distribution": dict(symbols),
        }
