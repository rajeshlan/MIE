from dataclasses import dataclass
from datetime import datetime
import uuid
import os

# 🔥 BOOTSTRAP CHECK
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
    system_paused: bool = False  # 🔥 First-class safety signal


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
        # ==================================================
        # FORCE PAPER MODE (Dev override)
        # ==================================================
        if os.getenv("FORCE_PAPER") == "1":
            return True

        # --------------------------------------------------
        # SYSTEM PAUSE
        # --------------------------------------------------
        if ctx.system_paused:
            print("❌ BLOCKED: system_paused")
            return False

        # --------------------------------------------------
        # ALLOW REPLAY + LIVE_DRY_RUN
        # --------------------------------------------------
        if ctx.mode in ("REPLAY", "LIVE_DRY_RUN"):
            return True

        # --------------------------------------------------
        # STRICT LIVE MODE ONLY
        # --------------------------------------------------
        if ctx.mode == "LIVE":

            if ctx.dry_run:
                print("❌ BLOCKED: LIVE + dry_run")
                return False

            # --------------------------------------------------
            # BOOTSTRAP MODE (Cold Start Allowance)
            # --------------------------------------------------
            closed_count = PaperTradeStore.closed_trades_count()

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

        # --------------------------------------------------
        # Unknown mode
        # --------------------------------------------------
        print(f"❌ BLOCKED: unknown mode {ctx.mode}")
        return False

    # --------------------------------------------------
    # 🚨 HARD ASSERTION LAYER
    # --------------------------------------------------
    @staticmethod
    def assert_safe(ctx: ExecutionContext):
        """
        Hard assertion layer.
        If this trips — system HALTS.
        """

        if ctx.mode == "LIVE" and ctx.dry_run:
            raise RuntimeError("FATAL: LIVE + DRY_RUN simultaneously")

        if ctx.system_paused:
            raise RuntimeError("FATAL: Execution attempted while system is paused")

        # 🔧 LIVE-only assertions
        if ctx.mode == "LIVE" and ctx.trust_snapshot.get("in_recovery"):
            raise RuntimeError("FATAL: LIVE execution attempted during recovery")

        if ctx.mode == "LIVE" and ctx.trust_snapshot.get("in_cooldown"):
            raise RuntimeError("FATAL: LIVE execution attempted during cooldown")
