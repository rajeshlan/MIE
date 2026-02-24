#execution/execution_router.py

from core.engine_logger import setup_engine_logger
from execution.execution_freeze import ExecutionContext


engine_logger = setup_engine_logger()


class ExecutionRouter:
    """
    Routes ExecutionIntent to the correct executor.
    """

    def __init__(
        self,
        *,
        paper_executor,
        shadow_executor=None,
        live_executor=None,
    ):
        self.paper_executor = paper_executor
        self.shadow_executor = shadow_executor
        self.live_executor = live_executor

    def route(self, *, intent, execution_ctx: ExecutionContext):
        if intent is None:
            return None

        mode = intent.mode

        if mode == "LIVE":
            if not self.live_executor:
                engine_logger.error("LIVE EXECUTOR NOT WIRED")
                return None

            return self.live_executor.execute(
                intent=intent,
                execution_ctx=execution_ctx,
            )

        elif mode in ("LIVE_DRY_RUN", "REPLAY", "PAPER"):
            if not self.paper_executor:
                engine_logger.error("PAPER EXECUTOR NOT WIRED")
                return None

            return self.paper_executor.execute(
                intent=intent,
                execution_ctx=execution_ctx,
            )

        elif mode == "SHADOW":
            if not self.shadow_executor:
                engine_logger.error("SHADOW EXECUTOR NOT WIRED")
                return None

            return self.shadow_executor.execute(
                intent=intent,
                execution_ctx=execution_ctx,
            )

        else:
            engine_logger.error(f"UNKNOWN EXECUTION MODE: {mode}")
            return None
