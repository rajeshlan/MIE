from dataclasses import dataclass
from datetime import datetime
import uuid
import os

from execution.state.paper_trade_store import PaperTradeStore


@dataclass(frozen=True)
class ExecutionContext:
    """
    Immutable execution context.
    Created ONCE per scan.
    Passed everywhere.
    Cannot be mutated.
    """
    execution_id: str
    mode: str
    dry_run: bool
    trust_snapshot: dict
    equity_snapshot: dict | None
    timestamp: datetime
    system_paused: bool = False


class ExecutionFreeze:
    """
    Final authority before ANY execution.
    If this says NO — nothing downstream may proceed.
    """

    # --------------------------------------------------
    # Context Builder
    # --------------------------------------------------
    @staticmethod
    def build_context(*, mode: str, dry_run: bool, trust_store, equity_curve):
        return ExecutionContext(
            execution_id=str(uuid.uuid4()),
            mode=mode,
            dry_run=dry_run,
            trust_snapshot=trust_store.snapshot(),
            equity_snapshot=equity_curve,
            timestamp=datetime.utcnow(),
            system_paused=False,
        )

    # --------------------------------------------------
    # 🔒 EXECUTION PERMISSION GATE (BOOTSTRAP ENABLED)
    # --------------------------------------------------
    @staticmethod
    def allow_execution(ctx: ExecutionContext) -> bool:
        if ctx.system_paused:
            print("❌ BLOCKED: system_paused")
            return False

        if ctx.mode in ("REPLAY", "LIVE_DRY_RUN"):
            return True

        if ctx.mode == "LIVE":
            if os.getenv("ENABLE_LIVE_ORDERS") != "1":
                print("❌ BLOCKED: ENABLE_LIVE_ORDERS is not enabled")
                return False

            if ctx.dry_run:
                print("❌ BLOCKED: LIVE + dry_run")
                return False

            # --------------------------------------------------
            # BOOTSTRAP MODE (Cold Start Allowance)
            # --------------------------------------------------
            closed_count = len(
                PaperTradeStore.get_closed(ctx.mode)
            )

            if closed_count == 0:
                print("🟢 BOOTSTRAP MODE ACTIVE — allowing first live trade")
                return True

            # --------------------------------------------------
            # NORMAL TRUST REQUIREMENT
            # --------------------------------------------------
            if not ctx.trust_snapshot or not ctx.trust_snapshot.get("store"):
                print("❌ BLOCKED: empty trust_snapshot")
                return False

            if ctx.trust_snapshot.get("in_recovery"):
                print("❌ BLOCKED: trust recovery")
                return False

            if ctx.trust_snapshot.get("in_cooldown"):
                print("❌ BLOCKED: trust cooldown")
                return False

            if ctx.equity_snapshot is None:
                print("❌ BLOCKED: no equity_snapshot")
                return False

            return True

        print(f"❌ BLOCKED: unknown mode {ctx.mode}")
        return False

    # --------------------------------------------------
    # 🚨 HARD ASSERTION LAYER
    # --------------------------------------------------
    @staticmethod
    def assert_safe(ctx: ExecutionContext):

        if ctx.mode == "LIVE" and ctx.dry_run:
            raise RuntimeError("FATAL: LIVE + DRY_RUN simultaneously")
        if ctx.mode == "LIVE" and os.getenv("ENABLE_LIVE_ORDERS") != "1":
            raise RuntimeError("FATAL: LIVE execution attempted without ENABLE_LIVE_ORDERS=1")

        if ctx.system_paused:
            raise RuntimeError("FATAL: Execution attempted while system is paused")

        if ctx.mode == "LIVE" and ctx.trust_snapshot.get("in_recovery"):
            raise RuntimeError("FATAL: LIVE execution attempted during recovery")

        if ctx.mode == "LIVE" and ctx.trust_snapshot.get("in_cooldown"):
            raise RuntimeError("FATAL: LIVE execution attempted during cooldown")
