# replay/replay_summary.py

from replay.replay_engine import ReplayEngine
from replay.replay_event import ReplayEvent
from execution.state.paper_trade_store import PaperTradeStore
from data.provider import MarketDataProvider


class ReplaySummary:
    """
    PHASE-130 — TRADE TRUTH ANALYTICS
    Computes MFE / MAE / PnL / bars held
    """

    @staticmethod
    def summarize_trade(trade: dict):
        provider = MarketDataProvider(live=False)
        engine = ReplayEngine(provider=provider)

        events = engine.replay_trade(trade)
        prices = [e.price for e in events if e.event != "ENTRY"]
        exit_event = next(e for e in events if e.event == "EXIT")

        entry = trade["filled_entry"]
        side = trade["side"]

        if side in ("LONG", "BUY"):
            mfe = max(prices) - entry
            mae = min(prices) - entry
            pnl = exit_event.price - entry
        else:
            mfe = entry - min(prices)
            mae = entry - max(prices)
            pnl = entry - exit_event.price

        bars_held = len(prices)

        expectancy = round(mfe / abs(mae), 3) if mae != 0 else 0.0

        return {
            "symbol": trade["symbol"],
            "side": side,
            "entry": entry,
            "exit": exit_event.price,
            "pnl": round(pnl, 2),
            "mfe": round(mfe, 2),
            "mae": round(mae, 2),
            "bars_held": bars_held,
            "exit_reason": exit_event.reason,
            "expectancy": expectancy,
        }
