# replay/replay_engine.py

from datetime import datetime, timezone
from replay.replay_event import ReplayEvent
from execution.paper_exit_engine import PaperExitEngine
from execution.state.paper_trade_store import PaperTradeStore

class ReplayEngine:
    """
    PHASE-129 — PAPER EXECUTION REPLAY ENGINE
    Reconstructs trade lifecycle candle-by-candle with timezone-aware logic.
    """

    def __init__(self, *, provider):
        self.provider = provider

    def replay_trade(self, trade: dict):
        symbol = trade["symbol"]
        timeframe = trade["timeframe"]
        now = datetime.now(timezone.utc)

        # --------------------------------------------------
        # ⏱️ TIMEZONE-AWARE TIMESTAMP NORMALIZATION
        # --------------------------------------------------
        opened_at_str = trade.get("opened_at")
        if not opened_at_str:
            return []

        opened_at = datetime.fromisoformat(opened_at_str)

        # Force UTC alignment to match provider data and system clock
        if opened_at.tzinfo is None:
            opened_at = opened_at.replace(tzinfo=timezone.utc)
        else:
            opened_at = opened_at.astimezone(timezone.utc)

        # 🧪 TTL ANOMALY GUARD
        held_minutes = (now - opened_at).total_seconds() / 60
        if held_minutes < 0 or held_minutes > 1440:
            print(f"⚠️ TTL anomaly {symbol} | held={held_minutes:.2f}m")
            held_minutes = 0

        # Fetch candles starting from the normalized open time
        candles = self.provider.fetch_after(
            symbol=symbol,
            timeframe=timeframe,
            start_time=opened_at,
        )

        events = []

        # --------------------------------------------------
        # 🏁 1. ENTRY EVENT
        # --------------------------------------------------
        events.append(
            ReplayEvent(
                ts=opened_at,
                symbol=symbol,
                price=trade.get("filled_entry") or trade.get("entry"),
                event="ENTRY",
            )
        )

        # --------------------------------------------------
        # 🔄 2. CANDLE REPLAY LOOP
        # --------------------------------------------------
        for candle in candles:
            price = candle["close"]
            
            # Re-evaluate exit conditions using the normalized fill data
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
                # Terminate replay for this trade once exit is triggered
                break

            # If no exit, record a "HOLD" event for visualization
            events.append(
                ReplayEvent(
                    ts=candle["timestamp"],
                    symbol=symbol,
                    price=price,
                    event="HOLD",
                )
            )

        return events