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
        shadow_executor=None,
        live_executor=None,
        allow_live_orders: bool = False,
    ):
        self.paper_executor = paper_executor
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

        mode = intent.mode

        # --------------------------------------------------
        # 🟢 LIVE EXECUTION (REAL MONEY)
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
        # 🟡 PAPER / DRY RUN / REPLAY
        # --------------------------------------------------
        elif mode in ("LIVE_DRY_RUN", "REPLAY", "PAPER"):
            if not self.paper_executor:
                engine_logger.error("PAPER EXECUTOR NOT WIRED")
                return None

            # CRITICAL: Returning the executor result to caller (main.py)
            return self.paper_executor.execute(
                intent=intent,
                execution_ctx=execution_ctx,
            )

        # --------------------------------------------------
        # 🟣 SHADOW EXECUTION (PARALLEL TESTING)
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
        # 🔴 ERROR CASE
        # --------------------------------------------------
        else:
            engine_logger.error(f"UNKNOWN EXECUTION MODE: {mode}")
            return None