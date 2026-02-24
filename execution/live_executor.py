from telemetry.live_event_stream import emit_event

from execution.execution_freeze import ExecutionFreeze, ExecutionContext


class LiveExecutor:
    """
    LIVE EXECUTOR — REAL DEMO TRADING

    ⚠️ Phase: Execution Flow Validation
    Position sizing is intentionally hardcoded small.
    """

    def __init__(self, connector):
        self.connector = connector

    def execute(self, *, intent, execution_ctx: ExecutionContext):

        # --------------------------------------------
        # 🔒 SAFETY LAYER
        # --------------------------------------------
        ExecutionFreeze.assert_safe(execution_ctx)

        if not ExecutionFreeze.allow_execution(execution_ctx):
            print(
                f"⛔ EXECUTION BLOCKED | "
                f"mode={execution_ctx.mode} | "
                f"dry_run={execution_ctx.dry_run}"
            )
            return False

        # --------------------------------------------
        # 🧠 Prepare Order
        # --------------------------------------------
        symbol = intent.symbol

        print("DEBUG INTENT SIDE:", intent.side)

        side = intent.side.upper()

        if side == "LONG":
            side = "BUY"
        elif side == "SHORT":
            side = "SELL"

        amount = 0.001
        leverage = 5

        print(f"🚀 EXECUTING LIVE DEMO ORDER | {symbol} | {side} | size={amount}")

        # 🔥 Emit attempt event
        emit_event(
            "LIVE_ORDER_ATTEMPT",
            {
                "symbol": symbol,
                "side": side,
                "mode": execution_ctx.mode,
            },
        )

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

            return True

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
