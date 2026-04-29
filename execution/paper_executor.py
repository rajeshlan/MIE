# execution/paper_executor.py

import random
import time
import logging
from datetime import datetime, timezone

from telemetry.live_event_stream import emit_event
from core.engine_logger import setup_engine_logger

from execution.execution_freeze import ExecutionFreeze, ExecutionContext
from execution.state.paper_trade_store import PaperTradeStore
from execution.capital.correlation_filter import CorrelationFilter
from execution.safety_ledger import SafetyLedger  
from core.symbol_store import SymbolStore             

# ✅ POSITION CONTROL & ALERTS
from core.context import POSITION_MODE
from alerts.router import AlertRouter
from alerts.throttle import AlertThrottle
from alerts.events import AlertEvent
from alerts.payloads import build_alert_payload

engine_logger = setup_engine_logger()

class PaperExecutor:
    """
    PHASE-103+ — SMART PAPER EXECUTION (LEVERAGE MODEL)
    
    ✔ 🧠 LEVERAGE MODEL: $2.00 Margin * Leverage sizing.
    ✔ 🛡️ RISK CAP: Hardcoded $1.00 USD max loss per trade.
    ✔ 🛑 SPAM BLOCK: Strict symbol deduplication.
    ✔ ⏱️ TTL ENGINE: 10-minute maximum hold time.
    """

    def __init__(self):
        self.safety = SafetyLedger()
        self.symbol_store = SymbolStore()
        self.MAX_HOLD_MINUTES = 10  # 🔥 TTL Constant

    def execute(self, *, intent, execution_ctx: ExecutionContext):
        """
        Handles entry logic with high-speed spam prevention.
        """
        symbol = intent.symbol
        
        # 🎯 STEP 3 DEBUG: Confirm the executor was reached
        print(f"🔥 ENTERED EXECUTOR: {symbol}")

        timeframe = getattr(intent, "timeframe", "5m") 
        entry_price = intent.entry
        
        engine_logger.info(f"ENTERED PaperExecutor.execute for {symbol} | TF: {timeframe}")

        # --------------------------------------------------
        # 🛡️ 1. SPAM & CONCURRENCY FILTERS
        # --------------------------------------------------
        active_trades = PaperTradeStore.get_active(execution_ctx.mode)
        
        # 🧪 FOURTH ISSUE DEBUG: Inspect active portfolio state
        print(f"DEBUG → ACTIVE TRADES: {[t.get('symbol') for t in active_trades]}")

        # 🔥 DUPLICATE BLOCK: Prevent double-entry on the same symbol
        existing_symbols = [t["symbol"] for t in active_trades]
        if symbol in existing_symbols:
            print(f"⚠️ SKIP {symbol} | Already in active trades.")
            engine_logger.warning(f"SKIP {symbol} | Spam Block: Trade already active.")
            self.symbol_store.mark_skipped(symbol, "DUPLICATE_ACTIVE_TRADE")
            return None

        # GLOBAL CONCURRENCY CAP
        MAX_CONCURRENT_TRADES = 3
        if len(active_trades) >= MAX_CONCURRENT_TRADES:
            print(f"⚠️ SKIP {symbol} | Global cap hit ({MAX_CONCURRENT_TRADES} active).")
            engine_logger.warning(f"SKIP {symbol} | Global cap hit.")
            self.symbol_store.mark_skipped(symbol, "MAX_CONCURRENT_REACHED")
            return None

        # --------------------------------------------------
        # 📊 2. SYSTEM SAFETY & STATE
        # --------------------------------------------------
        ExecutionFreeze.assert_safe(execution_ctx)

        if getattr(intent, "approved", False) is not True:
            print(f"❌ EXECUTION DENIED | {symbol} | Intent not approved.")
            self.symbol_store.mark_skipped(symbol, "APPROVAL_MISSING")
            return None

        # --------------------------------------------------
        # 💰 3. LEVERAGE-BASED POSITION SIZING
        # --------------------------------------------------
        # Simulating slight execution latency
        time.sleep(random.randint(50, 200) / 1000)

        MARGIN_PER_TRADE = 2.0
        DEFAULT_LEVERAGE = getattr(intent, "leverage", 10)
        MAX_RISK_USD = 1.0 
        
        stop_distance = abs(entry_price - intent.stop)
        if stop_distance <= 0: 
            self.symbol_store.mark_skipped(symbol, "INVALID_STOP_DISTANCE")
            return None

        notional_usd = MARGIN_PER_TRADE * DEFAULT_LEVERAGE
        raw_size = notional_usd / entry_price

        # Hard Risk Cap ($1.00 USD absolute loss limit)
        actual_risk = raw_size * stop_distance
        if actual_risk > MAX_RISK_USD:
            raw_size = MAX_RISK_USD / stop_distance

        pos_size = max(round(raw_size, 4), 0.0001)
        final_notional = pos_size * entry_price

        # --------------------------------------------------
        # 📝 4. BUILD & PERSIST TRADE
        # --------------------------------------------------
        fill = {
            "execution_id": execution_ctx.execution_id,
            "symbol": symbol,
            "timeframe": timeframe,
            "strategy": intent.strategy,
            "side": intent.side,
            "position": "LONG" if intent.side in ("LONG", "BUY") else "SHORT",
            "entry": entry_price,
            "stop": intent.stop,
            "target": intent.target,
            "status": "OPEN",
            "opened_at": datetime.now(timezone.utc).isoformat(),
            "position_size": pos_size,
            "notional_value": round(final_notional, 2),
            "applied_leverage": DEFAULT_LEVERAGE
        }

        PaperTradeStore.add_persistent(mode=execution_ctx.mode, trade=fill)
        self.symbol_store.mark_active(symbol, fill["execution_id"])

        # 📢 TELEGRAM / ALERT CONFIRMATION
        try:
            alert_router = AlertRouter(AlertThrottle())
            alert_router.emit({
                "symbol": symbol,
                "signal": getattr(intent, "side", "N/A"),
                "confidence": getattr(intent, "confidence", 0),
                "entry": entry_price,
                "stop": intent.stop,
                "target": intent.target,
                "message": f"✅ TRADE PLACED ON {symbol} | Size: {pos_size}",
                "type": "EXECUTION_CONFIRMATION"
            })
            print(f"✅ EXECUTION ALERT SENT: {symbol}")
        except Exception as e:
            print(f"❌ EXECUTION ALERT ERROR: {e}")

        return fill

    def manage_ttl(self, mode: str):
        """
        TTL ENGINE: Purges 'Zombie' trades held beyond MAX_HOLD_MINUTES.
        """
        active_trades = PaperTradeStore.get_active(mode)
        now = datetime.now(timezone.utc)

        for trade in active_trades:
            opened_at = datetime.fromisoformat(trade["opened_at"])
            duration_mins = (now - opened_at).total_seconds() / 60

            if duration_mins > self.MAX_HOLD_MINUTES:
                engine_logger.info(f"⏱️ TTL EXPIRED | {trade['symbol']} | Held {duration_mins:.1f}m. Closing.")
                self.settle_trade(trade, pnl=0.0)

    def settle_trade(self, trade: dict, pnl: float):
        """Finalizes trade records in the safety ledger and symbol store."""
        symbol = trade.get('symbol', 'UNKNOWN')
        self.safety.record_trade(pnl)
        
        trade["status"] = "SETTLED"
        trade["closed_at"] = datetime.now(timezone.utc).isoformat()
        
        self.symbol_store.update(symbol, {
            "status": "SETTLED", 
            "last_pnl": pnl,
            "closed_at": trade["closed_at"]
        })