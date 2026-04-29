# execution/live_executor.py

import os
import logging
import uuid
from datetime import datetime, timezone

from telemetry.live_event_stream import emit_event
from execution.execution_freeze import ExecutionFreeze, ExecutionContext
from execution.state.capital_store import CapitalStore
from execution.state.paper_trade_store import PaperTradeStore

# ✅ IMPORT POSITION CONTROL CONSTANTS
from core.context import POSITION_MODE

logger = logging.getLogger("MIE")

class LiveExecutor:
    """
    LIVE EXECUTOR — REAL MAINNET EXECUTION (LEVERAGE MODEL)

    ✔ 🧠 LEVERAGE MODEL: $2.00 Margin * Leverage sizing.
    ✔ 🛡️ RISK CAP: Hard-coded $1.00 USD max loss per trade (Mainnet Shield).
    ✔ 🛡️ DYNAMIC LEVERAGE: Pulls from strategy intent with 10x fallback.
    ✔ 🔒 HARD SAFETY: Triple-check for LIVE mode and Env variables.
    """

    def __init__(self, connector):
        self.connector = connector

    def execute(self, *, intent, execution_ctx: ExecutionContext):
        # 👉 STEP 1: Confirm execution flow
        print("🔥 LIVE ORDER EXECUTION STARTED")
        
        execution_mode = execution_ctx.mode
        
        # --------------------------------------------------
        # 🔒 1. HARD MODE & SAFETY CHECKS
        # --------------------------------------------------
        if execution_mode != "LIVE":
            print("⚠️ NOT IN LIVE MODE — aborting real execution")
            return False
        
        if os.getenv("ENABLE_LIVE_ORDERS") != "1":
            print("⛔ ENABLE_LIVE_ORDERS disabled — aborting real execution")
            return False

        ExecutionFreeze.assert_safe(execution_ctx)

        if not ExecutionFreeze.allow_execution(execution_ctx):
            print(f"⛔ EXECUTION BLOCKED | mode={execution_mode}")
            return False

        # Prevent duplicate symbol exposure
        if PaperTradeStore.has_active(intent.symbol, execution_mode):
            print(f"⛔ ACTIVE TRADE EXISTS — skipping {intent.symbol}")
            return False

        # --------------------------------------------------
        # 📊 2. PREPARE ORDER DETAILS
        # --------------------------------------------------
        symbol = intent.symbol
        entry_price = intent.entry
        side = intent.side.upper()
        
        if side in ("LONG", "BUY", "UP"):
            side = "BUY"
        elif side in ("SHORT", "SELL", "DOWN"):
            side = "SELL"

        stop_distance = abs(entry_price - intent.stop)
        if stop_distance <= 0:
            print(f"⚠️ STOP DISTANCE ZERO for {symbol} — skipping")
            return False

        # --------------------------------------------------
        # 💰 3. LEVERAGE-BASED POSITION SIZING (FIXED $2 MARGIN)
        # --------------------------------------------------
        MARGIN_PER_TRADE = 2.0
        leverage = getattr(intent, "leverage", 10) 
        MAX_RISK_USD = 1.0
        
        # 1️⃣ NOTIONAL CALCULATION
        notional_usd = MARGIN_PER_TRADE * leverage
        raw_size = notional_usd / entry_price

        # 2️⃣ RISK CAP ($1.00 USD Max Loss)
        actual_risk_at_sl = raw_size * stop_distance
        if actual_risk_at_sl > MAX_RISK_USD:
            print(f"⚠️ LIVE RISK CAP HIT | Scaling {symbol} to max ${MAX_RISK_USD} risk.")
            raw_size = MAX_RISK_USD / stop_distance

        # 3️⃣ FINAL SAFETY FLOOR & ROUNDING
        amount = max(round(raw_size, 4), 0.0001)

        if amount <= 0:
            print(f"⚠️ POSITION SIZE ZERO for {symbol} — skipping")
            return False

        # --------------------------------------------------
        # 🚀 4. PRE-FLIGHT LOGGING & TELEMETRY
        # --------------------------------------------------
        final_notional = amount * entry_price
        final_sl_risk = amount * stop_distance

        print(
            f"🚀 LIVE ORDER ATTEMPT | {symbol} | {side} | leverage={leverage}x | "
            f"size={amount} | Notional=${final_notional:.2f} | Risk=${final_sl_risk:.2f}"
        )

        emit_event(
            "LIVE_ORDER_ATTEMPT",
            {
                "symbol": symbol,
                "side": side,
                "size": amount,
                "leverage": leverage,
                "mode": execution_mode,
            },
        )

        # --------------------------------------------------
        # 🔥 5. EXECUTE REAL MARKET ORDER
        # --------------------------------------------------
        try:
            # Apply the dynamic leverage to the exchange
            self.connector.set_leverage(symbol, leverage)

            if side == "BUY":
                order = self.connector.buy(symbol, amount)
            elif side == "SELL":
                order = self.connector.sell(symbol, amount)
            else:
                print(f"❌ Unknown side: {side}")
                return False

            print("✅ ORDER PLACED:", order)

            # ✅ EXPLICIT TRADE PLACED CONFIRMATION LOG
            print(f"✅ TRADE PLACED ON {symbol}")
            
            # If a telegram integration is configured, uncomment the line below:
            # send_telegram(f"🚀 TRADE PLACED ON {symbol}")

            emit_event(
                "LIVE_ORDER_PLACED",
                {
                    "symbol": symbol,
                    "side": side,
                    "order_id": order.get("id") if isinstance(order, dict) else None,
                },
            )

            # --------------------------------------------------
            # ✅ STEP 1 — FIX EXECUTION STORAGE (CRITICAL)
            # --------------------------------------------------
            print("🚨 EXECUTION BLOCK HIT")

            from execution.state.paper_trade_store import PaperTradeStore
            import uuid
            from datetime import datetime

            trade = {
                "execution_id": str(uuid.uuid4()),
                "symbol": intent.symbol,
                "entry": intent.entry,
                "stop": intent.stop,
                "target": intent.target,
                "side": intent.signal,
                "status": "OPEN",
                "mode": execution_mode,
                "timestamp": datetime.utcnow().isoformat(),
                "confidence": intent.confidence,
            }

            PaperTradeStore.add_persistent(mode=execution_mode, trade=trade)

            print(f"📊 TRADE STORED (CORRECT): {intent.symbol}")

        except Exception as e:
            print(f"❌ LIVE ORDER FAILED for {symbol}: {e}")
            emit_event("LIVE_ORDER_FAILED", {"symbol": symbol, "error": str(e)})
            return False

        # --------------------------------------------------
        # 📌 6. PERSIST TRADE LOCALLY (SESSION STATE)
        # --------------------------------------------------
        now_iso = datetime.now(timezone.utc).isoformat()
        fill_price = (
            order.get("average")
            or order.get("price")
            or entry_price
        )

        ttl = getattr(intent, "max_hold_minutes", 15)

        session_trade = {
            "execution_id": execution_ctx.execution_id,
            "symbol": symbol,
            "position": "LONG" if side == "BUY" else "SHORT",
            "entry": float(fill_price),
            "stop": intent.stop,
            "target": intent.target,
            "position_size": amount,
            "applied_leverage": leverage,
            "opened_at": now_iso,
            "max_hold_minutes": ttl, 
            "status": "OPEN",
            "mode": execution_mode,
        }

        # Session trade tracking
        PaperTradeStore.add_persistent(mode=execution_mode, trade=session_trade)

        print(f"📦 LIVE TRADE PERSISTED | {symbol} | Fill: {fill_price} | TTL: {ttl}m")

        return session_trade