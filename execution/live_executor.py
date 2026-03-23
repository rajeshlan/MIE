# execution/live_executor.py

import os
from datetime import datetime, timezone

from telemetry.live_event_stream import emit_event
from execution.execution_freeze import ExecutionFreeze, ExecutionContext
from execution.state.capital_store import CapitalStore
from execution.state.paper_trade_store import PaperTradeStore


class LiveExecutor:
    """
    LIVE EXECUTOR — REAL MAINNET EXECUTION

    - Risk-based position sizing
    - Capital-integrated
    - Trade persistence enabled
    - Lifecycle engine compatible
    - Hard safety guard for LIVE mode only
    """

    def __init__(self, connector):
        self.connector = connector

    def execute(self, *, intent, execution_ctx: ExecutionContext):

        # --------------------------------------------------
        # 🔒 HARD MODE CHECK (prevents accidental execution)
        # --------------------------------------------------
        if execution_ctx.mode != "LIVE":
            print("⚠️ NOT IN LIVE MODE — aborting real execution")
            return False
        if os.getenv("ENABLE_LIVE_ORDERS") != "1":
            print("⛔ ENABLE_LIVE_ORDERS disabled — aborting real execution")
            return False

        # --------------------------------------------------
        # 🔒 SAFETY LAYER
        # --------------------------------------------------
        ExecutionFreeze.assert_safe(execution_ctx)

        if not ExecutionFreeze.allow_execution(execution_ctx):
            print(
                f"⛔ EXECUTION BLOCKED | "
                f"mode={execution_ctx.mode} | "
                f"dry_run={execution_ctx.dry_run}"
            )
            return False

        # Prevent duplicate symbol exposure
        if PaperTradeStore.has_active(intent.symbol, execution_ctx.mode):
            print(f"⛔ ACTIVE TRADE EXISTS — skipping {intent.symbol}")
            return False

        # --------------------------------------------------
        # 🧠 Prepare Order
        # --------------------------------------------------
        symbol = intent.symbol

        side = intent.side.upper()
        if side == "LONG":
            side = "BUY"
        elif side == "SHORT":
            side = "SELL"

        # --------------------------------------------------
        # 💰 RISK-BASED POSITION SIZING
        # --------------------------------------------------
        capital = CapitalStore.load()

        risk_pct = capital["risk_per_trade_pct"] / 100
        balance = capital["balance"]

        risk_amount = balance * risk_pct
        stop_distance = abs(intent.entry - intent.stop)

        if stop_distance == 0:
            print("⚠️ STOP DISTANCE ZERO — skipping")
            return False

        amount = round(risk_amount / stop_distance, 4)

        # Safety clamp (avoid zero-size orders)
        if amount <= 0:
            print("⚠️ POSITION SIZE ZERO — skipping")
            return False

        leverage = 5

        print(f"🚀 LIVE ORDER | {symbol} | {side} | size={amount}")

        emit_event(
            "LIVE_ORDER_ATTEMPT",
            {
                "symbol": symbol,
                "side": side,
                "size": amount,
                "mode": execution_ctx.mode,
            },
        )

        # --------------------------------------------------
        # 🔥 EXECUTE REAL MARKET ORDER
        # --------------------------------------------------
        try:
            self.connector.set_leverage(symbol, leverage)

            if side == "BUY":
                order = self.connector.buy(symbol, amount)
            elif side == "SELL":
                order = self.connector.sell(symbol, amount)
            else:
                print("❌ Unknown side")
                return False

            print("✅ ORDER PLACED:", order)

            emit_event(
                "LIVE_ORDER_PLACED",
                {
                    "symbol": symbol,
                    "side": side,
                    "order_id": order.get("id") if isinstance(order, dict) else None,
                },
            )

        except Exception as e:
            print("❌ LIVE ORDER FAILED:", e)

            emit_event(
                "LIVE_ORDER_FAILED",
                {
                    "symbol": symbol,
                    "error": str(e),
                },
            )

            return False

        # --------------------------------------------------
        # 📌 Persist Trade Locally (Lifecycle compatible)
        # --------------------------------------------------
        now_iso = datetime.now(timezone.utc).isoformat()

        fill_price = (
            order.get("average")
            or order.get("price")
            or intent.entry
        )

        trade = {
            "execution_id": execution_ctx.execution_id,
            "symbol": symbol,
            "position": "LONG" if side == "BUY" else "SHORT",
            "entry": float(fill_price),
            "stop": intent.stop,
            "target": intent.target,
            "position_size": amount,
            "opened_at": now_iso,
            "max_hold_minutes": 5,  # keep TTL for safety
            "status": "OPEN",
            "mode": execution_ctx.mode,
        }

        PaperTradeStore.add_persistent(
            mode=execution_ctx.mode,
            trade=trade,
        )

        print(f"📦 TRADE STORED | {symbol}")

        return trade
