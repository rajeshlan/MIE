# execution/execution_router.py

from core.engine_logger import setup_engine_logger
from execution.execution_freeze import ExecutionContext

engine_logger = setup_engine_logger()

class ExecutionRouter:
    """
    Routes ExecutionIntent to the correct executor.
    
    CRITICAL: This method MUST return the execution result dictionary 
    to ensure Telemetry/Alerting layers receive the final trade data.
    """

    def __init__(
        self,
        *,
        paper_executor,
        active_trade_store,  # ✅ Required for Fix 1
        shadow_executor=None,
        live_executor=None,
        allow_live_orders: bool = False,
    ):
        self.paper_executor = paper_executor
        self.active_trade_store = active_trade_store
        self.shadow_executor = shadow_executor
        self.live_executor = live_executor
        self.allow_live_orders = allow_live_orders

    def route(self, *, intent, execution_ctx: ExecutionContext):
        """
        Routes the intent based on the execution mode.
        Returns: dict containing execution details (fills, ids, alert_data) or None.
        """
        if intent is None:
            return None

        # Determine mode/metadata from intent object
        mode = getattr(intent, "mode", "PAPER")
        symbol = getattr(intent, "symbol", "UNKNOWN")
        confidence = getattr(intent, "confidence", 0)

        # --------------------------------------------------
        # 🚫 1. GLOBAL VALIDATION GATE (BLOCK INVALID EXECUTION)
        # --------------------------------------------------
        entry = getattr(intent, "entry", None)
        stop = getattr(intent, "stop", None)
        
        if entry is None or stop is None:
            print(f"❌ EXECUTION BLOCKED | {symbol} | Missing Entry ({entry}) or SL ({stop})")
            engine_logger.error(f"Execution blocked for {symbol}: Missing critical price levels.")
            return None

        # --------------------------------------------------
        # 🚦 2. ROUTER-LEVEL CONFIDENCE GATE (FIX 2)
        # --------------------------------------------------
        MIN_CONFIDENCE = 0.5
        
        if confidence is None or confidence < MIN_CONFIDENCE:
            print(f"❌ EXECUTION BLOCKED | {symbol} | Low Confidence: {confidence:.4f}")
            return None

        # --------------------------------------------------
        # 🚫 3. DUPLICATE TRADE PREVENTION (FIX 1)
        # --------------------------------------------------
        # Check against the trade store before calling executors
        if hasattr(self.active_trade_store, "is_active"):
            if self.active_trade_store.is_active(symbol):
                print(f"⚠️ BLOCKED: {symbol} already has active trade")
                return None
        elif hasattr(self.active_trade_store, "get_active"):
            # Fallback if the store uses a list-based check
            active_symbols = [t.get("symbol") for t in self.active_trade_store.get_active(mode)]
            if symbol in active_symbols:
                print(f"⚠️ BLOCKED: {symbol} already has active trade (via list check)")
                return None

        # --------------------------------------------------
        # 🟢 4. LIVE EXECUTION (REAL MONEY)
        # --------------------------------------------------
        if mode == "LIVE":
            if not self.allow_live_orders:
                engine_logger.error("LIVE ROUTE BLOCKED BY POLICY")
                return None
            if not self.live_executor:
                engine_logger.error("LIVE EXECUTOR NOT WIRED")
                return None

            return self.live_executor.execute(
                intent=intent,
                execution_ctx=execution_ctx,
            )

        # --------------------------------------------------
        # 🟡 5. PAPER / DRY RUN / REPLAY
        # --------------------------------------------------
        elif mode in ("LIVE_DRY_RUN", "REPLAY", "PAPER"):
            if not self.paper_executor:
                engine_logger.error("PAPER EXECUTOR NOT WIRED")
                return None

            # 🎯 DEBUG CALL: Verify the handoff is happening
            print(f"🔥 ROUTING TO PAPER EXECUTOR: {symbol} | approved={getattr(intent, 'approved', False)} | mode={mode}")

            # CRITICAL: Returning the executor result to caller
            return self.paper_executor.execute(
                intent=intent,
                execution_ctx=execution_ctx,
            )

        # --------------------------------------------------
        # 🟣 6. SHADOW EXECUTION (PARALLEL TESTING)
        # --------------------------------------------------
        elif mode == "SHADOW":
            if not self.shadow_executor:
                engine_logger.error("SHADOW EXECUTOR NOT WIRED")
                return None

            return self.shadow_executor.execute(
                intent=intent,
                execution_ctx=execution_ctx,
            )

        # --------------------------------------------------
        # 🔴 7. ERROR CASE
        # --------------------------------------------------
        else:
            engine_logger.error(f"UNKNOWN EXECUTION MODE: {mode}")
            return None