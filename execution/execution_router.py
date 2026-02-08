# execution/execution_router.py

from execution.execution_freeze import ExecutionContext


class ExecutionRouter:
    """
    PHASE-127
    Routes ExecutionIntent to the correct executor.
    NO eligibility checks here.
    """

    def __init__(
        self,
        *,
        paper_executor,
        shadow_executor=None,
        live_executor=None,
    ):
        # Keyword-only by design — positional args are forbidden
        self.paper = paper_executor
        self.shadow = shadow_executor
        self.live = live_executor

    def route(self, *, intent, execution_ctx: ExecutionContext):
        if intent is None:
            return None

        if intent.mode == "PAPER":
            return self.paper.execute(
                intent=intent,
                execution_ctx=execution_ctx,
            )

        if intent.mode == "SHADOW":
            if not self.shadow:
                return None
            return self.shadow.execute(
                intent=intent,
                execution_ctx=execution_ctx,
            )

        if intent.mode == "LIVE":
            if not self.live:
                print("⛔ LIVE EXECUTOR NOT WIRED")
                return None
            return self.live.execute(
                intent=intent,
                execution_ctx=execution_ctx,
            )

        print(f"❌ UNKNOWN EXECUTION MODE: {intent.mode}")
        return None
