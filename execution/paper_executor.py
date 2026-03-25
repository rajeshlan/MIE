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
    ✔ 🛑 HARD CAP: Limits position notional value to 10% of total balance.
    ✔ 🧪 RISK DEBUG: Prints intended vs actual risk for surgical visibility.
    ✔ 🔔 ULTIMATE ALERT FIX: Merged Intent + Fill Payload.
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

        # Hard approval provenance gate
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
        # 📊 3. SIMULATED FILL & ADVANCED POSITION SIZING
        # --------------------------------------------------
        latency_ms = random.randint(50, 200)
        time.sleep(latency_ms / 1000)

        capital = CapitalStore.load()
        balance = capital.get("balance", 0)
        
        # 💸 Base Risk Calculation (Dollar amount to lose if SL hit)
        risk_per_trade_pct = capital.get("risk_per_trade_pct", 1.0)
        risk_amount = balance * (risk_per_trade_pct / 100)
        
        stop_dist = abs(intent.entry - intent.stop)
        
        if stop_dist <= 0: 
            self.symbol_store.mark_skipped(symbol, "INVALID_STOP_DISTANCE")
            return None

        # 🎯 TRUE RISK-BASED POSITION SIZING
        raw_size = risk_amount / stop_dist

        # 🛡️ HARD EXPOSURE CAP (CRITICAL FIX)
        max_position_pct = 0.1  # 10% capital cap
        max_position_value = balance * max_position_pct
        
        position_value = raw_size * intent.entry

        # Safety Check: If sizing exceeds 10% of equity, clamp it down
        if position_value > max_position_value:
            engine_logger.warning(
                f"⚠️ CAP HIT | Scaling {symbol} down. "
                f"Attempted: ${position_value:.2f} | Max: ${max_position_value:.2f}"
            )
            raw_size = max_position_value / intent.entry

        # Final position size rounded for exchange compliance
        pos_size = round(raw_size, 4)
        
        # 🧪 DEBUG (VERY IMPORTANT)
        actual_risk = pos_size * stop_dist
        print(
            f"🧪 RISK CHECK | {symbol} | intended=${risk_amount:.2f} | "
            f"actual=${actual_risk:.2f} | pos_val=${(pos_size * intent.entry):.2f}"
        )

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
            "notional_value": round(pos_size * intent.entry, 2)
        }

        # Store in persistence layer
        PaperTradeStore.add_persistent(mode=execution_ctx.mode, trade=fill)
        self.symbol_store.mark_active(symbol, fill["execution_id"])

        # --------------------------------------------------
        # 🔔 5. ALERT EMISSION (MERGED DATA)
        # --------------------------------------------------
        try:
            payload_source = {
                **intent.__dict__,
                **fill
            }

            alert_data = build_alert_payload(
                payload_source,
                mode=execution_ctx.mode
            )

            router = AlertRouter(throttle=AlertThrottle())
            event = AlertEvent(alert_data)
            router.emit(event)

            engine_logger.info(f"🔔 ALERT SUCCESS | {symbol}")

        except Exception as e:
            engine_logger.error(f"❌ Alert failed for {symbol}: {e}")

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