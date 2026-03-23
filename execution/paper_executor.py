# execution/paper_executor.py

import random
import time
import logging
from datetime import datetime, timezone

from telemetry.live_event_stream import emit_event
from core.engine_logger import setup_engine_logger

from execution.execution_freeze import ExecutionFreeze, ExecutionContext
from execution.state.paper_trade_store import PaperTradeStore
from execution.state.capital_store import CapitalStore
from execution.capital.correlation_filter import CorrelationFilter
from execution.safety_ledger import SafetyLedger  
from core.symbol_store import SymbolStore        

# ✅ CORRECT ALERTS IMPORTS
from alerts.router import AlertRouter
from alerts.throttle import AlertThrottle
from alerts.events import AlertEvent
from alerts.payloads import build_alert_payload

engine_logger = setup_engine_logger()

class PaperExecutor:
    """
    PHASE-103+ — SMART PAPER EXECUTION
    
    ✔ 🛡️ DEDUP: Prevents duplicate trades for the same symbol.
    ✔ Latency Simulation & Position Sizing.
    ✔ 🔔 ULTIMATE ALERT FIX: Merged Intent + Fill Payload.
    ✔ 🧪 DEBUG: Added lifecycle prints for alerting.
    """

    def __init__(self):
        self.safety = SafetyLedger()
        self.symbol_store = SymbolStore()

    def execute(self, *, intent, execution_ctx: ExecutionContext):
        """
        Handles the entry logic for a paper trade with a hard deduplication check.
        """
        symbol = intent.symbol
        timeframe = getattr(intent, "timeframe", "5m") 
        
        engine_logger.info(f"ENTERED PaperExecutor.execute for {symbol} | TF: {timeframe}")

        # --------------------------------------------------
        # 🛡️ 1. CRITICAL DEDUPLICATION CHECK
        # --------------------------------------------------
        # Prevent duplicate trades for same symbol within current active window
        active_trades = PaperTradeStore.get_active(execution_ctx.mode)
        
        for t in active_trades:
            if t["symbol"] == symbol and t["status"] == "OPEN":
                engine_logger.warning(f"SKIP {symbol} | Already active trade exists. Preventing duplicate entry.")
                self.symbol_store.mark_skipped(symbol, "DUPLICATE_ACTIVE_TRADE")
                return None

        # --------------------------------------------------
        # 📊 2. INITIAL SYMBOL UPDATE & SYSTEM SAFETY
        # --------------------------------------------------
        self.symbol_store.update(symbol, {
            "last_seen": datetime.now(timezone.utc).isoformat(),
            "strategy": intent.strategy,
            "timeframe": timeframe,
            "confidence": intent.confidence,
            "status": "EVALUATING",
            "reason": None
        })

        ExecutionFreeze.assert_safe(execution_ctx)

        # Hard approval provenance gate (replay integrity)
        if getattr(intent, "approved", False) is not True:
            reason = "APPROVAL_MISSING"
            engine_logger.warning(f"BLOCK | {symbol} | {reason}")
            self.symbol_store.mark_skipped(symbol, reason)
            return None

        # Validation Guard
        if not getattr(intent, "is_valid", True):
            reason = getattr(intent, "validation_reason", "INVALID_INTENT")
            engine_logger.warning(f"BLOCK | {symbol} | {reason}")
            self.symbol_store.mark_skipped(symbol, reason)
            return None

        # --------------------------------------------------
        # 📊 3. SIMULATED FILL & POSITION SIZING
        # --------------------------------------------------
        # Latency simulation: Real markets aren't instant
        latency_ms = random.randint(50, 200)
        time.sleep(latency_ms / 1000)

        capital = CapitalStore.load()
        risk_amount = capital["balance"] * (capital["risk_per_trade_pct"] / 100)
        stop_dist = abs(intent.entry - intent.stop)
        
        if stop_dist <= 0: 
            self.symbol_store.mark_skipped(symbol, "INVALID_STOP_DISTANCE")
            return None
            
        pos_size = round(risk_amount / stop_dist, 4)

        # --------------------------------------------------
        # 📝 4. BUILD & PERSIST TRADE
        # --------------------------------------------------
        leverage = getattr(intent, "leverage", 3)
        regime = getattr(intent, "regime", "UNKNOWN")
        position_type = "LONG" if intent.side in ("LONG", "BUY") else "SHORT"

        fill = {
            "execution_id": execution_ctx.execution_id,
            "symbol": symbol,
            "timeframe": timeframe,
            "strategy": intent.strategy,
            "regime": regime,
            "side": intent.side,
            "position": position_type,
            "entry": intent.entry,
            "stop": intent.stop,
            "target": intent.target,
            "confidence": intent.confidence,
            "leverage": leverage,
            "status": "OPEN",
            "opened_at": datetime.now(timezone.utc).isoformat(),
            "position_size": pos_size,
        }

        # Store in persistence layer
        PaperTradeStore.add_persistent(mode=execution_ctx.mode, trade=fill)
        self.symbol_store.mark_active(symbol, fill["execution_id"])

        # --------------------------------------------------
        # 🔔 5. ALERT EMISSION (MERGED DATA)
        # --------------------------------------------------
        try:
            # Merge intent metadata with physical fill data for complete alert payload
            payload_source = {
                **intent.__dict__,
                **fill
            }

            alert_data = build_alert_payload(
                payload_source,
                mode=execution_ctx.mode
            )

            # Debug logs for production tracking
            print(f"🧪 DEBUG: Emitting alert for {symbol} ({position_type})")

            router = AlertRouter(throttle=AlertThrottle())
            event = AlertEvent(alert_data)
            router.emit(event)

            engine_logger.info(f"🔔 ALERT SUCCESS | {symbol}")

        except Exception as e:
            # Shield execution from alerting bugs
            engine_logger.error(f"❌ Alert failed for {symbol}: {e}")

        # Return the fill to ExecutionRouter -> main.py for telemetry recording
        return fill

    def settle_trade(self, trade: dict, pnl: float):
        """
        Updates safety metrics and symbols store when a trade closes.
        """
        symbol = trade.get('symbol', 'UNKNOWN')
        engine_logger.info(f"Settling {symbol} | PnL: {pnl}")
        
        self.safety.record_trade(pnl)
        
        self.symbol_store.update(symbol, {
            "status": "SETTLED", 
            "last_pnl": pnl,
            "closed_at": datetime.now(timezone.utc).isoformat()
        })