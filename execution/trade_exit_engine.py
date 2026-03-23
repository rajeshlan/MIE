# execution/trade_exit_engine.py

from datetime import datetime, timezone
from execution.state.paper_trade_store import PaperTradeStore
from telemetry.live_event_stream import emit_event

class TradeExitEngine:
    """
    Handles automatic closing of paper trades based on TP, SL, or TTL logic.
    Ensures timezone-aware calculations to prevent premature TTL exits.
    """

    @staticmethod
    def evaluate(*, data_provider, mode: str):
        active_trades = PaperTradeStore.get_active(mode)

        if not active_trades:
            return

        now = datetime.now(timezone.utc)

        for trade in active_trades:
            symbol = trade.get("symbol")
            # ✅ Safe guard for timeframe with a 5m fallback
            timeframe = trade.get("timeframe", "5m") 

            if not symbol:
                continue

            # Fetch the most recent candle to check exit conditions
            df = data_provider.fetch(symbol, timeframe, limit=1)

            if df is None or df.empty:
                continue

            current_price = float(df["close"].iloc[-1])
            side = trade.get("position") or trade.get("side")
            stop = float(trade.get("stop", 0))
            target = float(trade.get("target", 0))

            exit_reason = None

            # --------------------------------------------------
            # 🎯 1. PRICE-BASED EXITS (TP / SL)
            # --------------------------------------------------
            if side in ["LONG", "BUY"]:
                if current_price >= target and target > 0:
                    exit_reason = "TP"
                elif current_price <= stop and stop > 0:
                    exit_reason = "SL"

            elif side in ["SHORT", "SELL"]:
                if current_price <= target and target > 0:
                    exit_reason = "TP"
                elif current_price >= stop and stop > 0:
                    exit_reason = "SL"

            # --------------------------------------------------
            # ⏳ 2. TIME-BASED EXITS (TTL - Time To Live)
            # --------------------------------------------------
            # ✅ FIX: Timezone Normalization & Anomaly Guard
            if not exit_reason:
                opened_at_str = trade.get("opened_at")
                if opened_at_str:
                    try:
                        opened_at = datetime.fromisoformat(opened_at_str)
                        
                        # Normalize to UTC
                        if opened_at.tzinfo is None:
                            opened_at = opened_at.replace(tzinfo=timezone.utc)
                        else:
                            opened_at = opened_at.astimezone(timezone.utc)

                        # Default max hold to 120 mins if not specified
                        max_hold = trade.get("max_hold_minutes", 120) 

                        minutes_open = (now - opened_at).total_seconds() / 60

                        # Anomaly check: reset if negative or unrealistic (60m safety buffer)
                        if minutes_open < 0 or minutes_open > 1440:
                            print(f"⚠️ TTL anomaly {symbol} | held={minutes_open:.2f}m — ignoring for this tick")
                            minutes_open = 0

                        if minutes_open >= max_hold:
                            exit_reason = "TTL"
                    except (ValueError, TypeError):
                        pass # Ignore malformed timestamps

            # --------------------------------------------------
            # 🚪 3. EXECUTE EXIT
            # --------------------------------------------------
            if exit_reason:
                TradeExitEngine._close_trade(
                    trade=trade,
                    mode=mode,
                    current_price=current_price,
                    reason=exit_reason,
                )

    @staticmethod
    def _close_trade(*, trade, mode, current_price, reason):
        # Ensure we have a valid entry price for PnL calculation
        entry = float(trade.get("filled_entry") or trade.get("entry") or current_price)
        side = trade.get("position") or trade.get("side")

        if side in ["LONG", "BUY"]:
            pnl = current_price - entry
        else:
            pnl = entry - current_price

        # Update Trade Object
        trade["status"] = "CLOSED"
        trade["exit_price"] = current_price
        trade["exit_reason"] = reason
        trade["closed_at"] = datetime.now(timezone.utc).isoformat()
        trade["pnl"] = round(pnl, 6)

        # Persistence: Swap from Active to Persistent Store
        PaperTradeStore.remove(mode, trade["execution_id"])
        PaperTradeStore.add_persistent(mode, trade)

        # Telemetry
        emit_event(
            "PAPER_TRADE_CLOSED",
            {
                "symbol": trade["symbol"],
                "position": side,
                "exit_reason": reason,
                "pnl": trade["pnl"],
                "mode": mode,
            },
        )

        print(f"🚪 CLOSED {trade['symbol']} | {reason} | pnl={trade['pnl']}")