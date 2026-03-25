# execution/trade_lifecycle_engine.py

from datetime import datetime, timezone
from execution.state.paper_trade_store import PaperTradeStore
from execution.state.capital_store import CapitalStore  
from telemetry.live_event_stream import emit_event
from utils.price_precision import format_price

class TradeLifecycleEngine:
    """
    Handles TP / SL / TTL (Time-To-Live) closure of open paper trades.
    Includes high-visibility debug logging with dynamic price precision.
    """

    @staticmethod
    def process_open_trades(price_lookup: dict, mode: str):
        open_trades = PaperTradeStore.get_active(mode)

        if not open_trades:
            return

        now = datetime.now(timezone.utc)

        for trade in open_trades:
            symbol = trade["symbol"]

            if symbol not in price_lookup:
                continue

            current_price = float(price_lookup[symbol])
            position = trade["position"]
            entry = float(trade["entry"])
            stop = float(trade["stop"])
            target = float(trade["target"])
            
            # --------------------------------------------------
            # 🧪 DEBUG: LIFECYCLE MONITORING (FIXED PRECISION)
            # --------------------------------------------------
            # ✅ FIX: Added 'symbol' argument to format_price for dynamic precision
            print(
                f"🧪 LIFECYCLE {symbol} | "
                f"price={format_price(symbol, current_price)} | "
                f"entry={format_price(symbol, entry)} | "
                f"stop={format_price(symbol, stop)} | "
                f"target={format_price(symbol, target)}"
            )

            exit_reason = None

            # -----------------------------
            # 🎯 TP / SL CHECK
            # -----------------------------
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

            # -----------------------------
            # ⏱️ TTL (TIME-TO-LIVE) CHECK — TIMEZONE SAFE
            # -----------------------------
            opened_at_str = trade.get("opened_at")
            if not opened_at_str:
                continue
                
            opened_at = datetime.fromisoformat(opened_at_str)
            
            # Force UTC alignment to prevent "Instant TTL" bugs
            if opened_at.tzinfo is None:
                opened_at = opened_at.replace(tzinfo=timezone.utc)
            else:
                opened_at = opened_at.astimezone(timezone.utc)

            held_minutes = (now - opened_at).total_seconds() / 60
            
            # 🛑 TTL ANOMALY GUARD: If time is negative or impossible, reset to 0
            if held_minutes < 0 or held_minutes > 1440: # 1440m = 24h safety cap
                print(f"⚠️ TTL anomaly {symbol} | held={held_minutes:.2f}m — forcing reset")
                held_minutes = 0

            max_hold = trade.get("max_hold_minutes", 5)

            # 🧪 DEBUG: TTL MONITORING
            print(
                f"⏱️ TTL {symbol} | held={held_minutes:.2f}m / {max_hold}m"
            )

            if held_minutes >= max_hold:
                exit_reason = "TTL"

            # If no exit condition met, move to next trade
            if not exit_reason:
                continue

            # -----------------------------
            # 🏁 CLOSE TRADE
            # -----------------------------
            trade["status"] = exit_reason
            trade["closed_at"] = now.isoformat()
            trade["exit_price"] = current_price

            # Calculate PnL
            if position == "LONG":
                raw_pnl = current_price - entry
            else:
                raw_pnl = entry - current_price

            # Round PnL to standard 2-decimal currency format
            trade["pnl"] = round(
                raw_pnl * trade["position_size"], 2
            )

            # Persist the closure
            PaperTradeStore.update_trade(
                mode=mode,
                execution_id=trade["execution_id"],
                updated_trade=trade,
            )

            # Update capital store with realized PnL
            CapitalStore.update_after_trade(trade["pnl"])

            # Update Strategy/Regime Trust (Optional Attribution)
            try:
                from attribution.trust_store import StrategyRegimeTrustStore
                trust_store = StrategyRegimeTrustStore.load(mode=mode)
                strategy = trade.get("strategy", "UNKNOWN")
                regime = trade.get("regime", "UNKNOWN")
                pnl = trade.get("pnl", 0)
                trust_store.record_outcome(strategy, regime, pnl, mode=mode)
            except Exception:
                pass

            # Notify system via event stream
            emit_event(
                "PAPER_TRADE_CLOSED",
                {
                    "symbol": symbol,
                    "reason": exit_reason,
                    "pnl": trade["pnl"],
                    "mode": mode,
                },
            )
            print(f"✅ CLOSED {symbol} via {exit_reason} | PnL: {trade['pnl']}")