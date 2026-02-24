# execution/trade_lifecycle_engine.py

from datetime import datetime, timezone, timedelta

from execution.state.paper_trade_store import PaperTradeStore
from telemetry.live_event_stream import emit_event
from core.engine_logger import setup_engine_logger

engine_logger = setup_engine_logger()


class TradeLifecycleEngine:
    """
    Handles TP/SL/TTL closure of open paper trades.
    """

    @staticmethod
    def process_open_trades(*, price_lookup: dict, mode: str):
        """
        price_lookup: { "BTCUSDT": 63000.0, ... }
        """

        open_trades = PaperTradeStore.get_active(mode)

        if not open_trades:
            return

        now = datetime.now(timezone.utc)

        for trade in open_trades:
            symbol = trade["symbol"]

            if symbol not in price_lookup:
                continue

            current_price = price_lookup[symbol]

            position = trade["position"]
            entry = trade["filled_entry"]
            stop = trade["stop"]
            target = trade["target"]

            exit_reason = None

            # -----------------------
            # TP / SL logic
            # -----------------------

            if position == "LONG":
                if current_price >= target:
                    exit_reason = "TP"
                elif current_price <= stop:
                    exit_reason = "SL"

            elif position == "SHORT":
                if current_price <= target:
                    exit_reason = "TP"
                elif current_price >= stop:
                    exit_reason = "SL"

            # -----------------------
            # TTL expiry
            # -----------------------

            opened_at = datetime.fromisoformat(trade["opened_at"])
            ttl_minutes = trade.get("max_hold_minutes", 5)

            if not exit_reason:
                if now - opened_at >= timedelta(minutes=ttl_minutes):
                    exit_reason = "TTL"

            if not exit_reason:
                continue

            # -----------------------
            # Close trade
            # -----------------------

            pnl = TradeLifecycleEngine._calculate_pnl(
                position,
                entry,
                current_price
            )

            trade["status"] = exit_reason
            trade["exit_price"] = current_price
            trade["closed_at"] = now.isoformat()
            trade["pnl"] = round(pnl, 4)
            trade["exit_reason"] = exit_reason

            PaperTradeStore.remove(mode, trade["execution_id"])
            PaperTradeStore.add_persistent(mode, trade)

            engine_logger.info(
                f"CLOSED {symbol} | {exit_reason} | pnl={pnl}"
            )

            emit_event(
                "PAPER_TRADE_CLOSED",
                {
                    "symbol": symbol,
                    "reason": exit_reason,
                    "pnl": pnl,
                    "mode": mode,
                },
            )

    @staticmethod
    def _calculate_pnl(position, entry, exit_price):
        if position == "LONG":
            return exit_price - entry
        else:
            return entry - exit_price