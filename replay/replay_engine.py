# replay/replay_engine.py

from datetime import datetime
from replay.replay_event import ReplayEvent
from execution.paper_exit_engine import PaperExitEngine
from execution.state.paper_trade_store import PaperTradeStore


class ReplayEngine:
    """
    PHASE-129 — PAPER EXECUTION REPLAY ENGINE
    Reconstructs trade lifecycle candle-by-candle.
    """

    def __init__(self, *, provider):
        self.provider = provider

    def replay_trade(self, trade: dict):
        symbol = trade["symbol"]
        timeframe = trade["timeframe"]

        opened_at = datetime.fromisoformat(trade["opened_at"])
        candles = self.provider.fetch_after(
            symbol=symbol,
            timeframe=timeframe,
            start_time=opened_at,
        )

        events = []

        # ENTRY EVENT
        events.append(
            ReplayEvent(
                ts=opened_at,
                symbol=symbol,
                price=trade["filled_entry"],
                event="ENTRY",
            )
        )

        for candle in candles:
            price = candle["close"]

            exit_event = PaperExitEngine.evaluate(
                fill=trade,
                price=price,
            )

            if exit_event:
                events.append(
                    ReplayEvent(
                        ts=candle["timestamp"],
                        symbol=symbol,
                        price=price,
                        event="EXIT",
                        reason=exit_event["reason"],
                        pnl=exit_event["pnl"],
                    )
                )
                break

            events.append(
                ReplayEvent(
                    ts=candle["timestamp"],
                    symbol=symbol,
                    price=price,
                    event="HOLD",
                )
            )

        return events
