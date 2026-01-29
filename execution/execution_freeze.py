from dataclasses import dataclass
from datetime import datetime
import uuid
import os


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
    system_paused: bool = False  # 🔥 ADDED — first-class safety signal


class ExecutionFreeze:
    """
    Final authority before ANY execution.
    If this says NO — nothing downstream may proceed.
    """

    @staticmethod
    def build_context(*, mode: str, dry_run: bool, trust_store, equity_curve):
        return ExecutionContext(
            execution_id=str(uuid.uuid4()),
            mode=mode,
            dry_run=dry_run,
            trust_snapshot=trust_store.snapshot(),
            equity_snapshot=equity_curve,
            timestamp=datetime.utcnow(),
            system_paused=False,  # default, explicit
        )

    @staticmethod
    def allow_execution(ctx: ExecutionContext) -> bool:
        # ==================================================
        # PHASE-104.6 — FORCE PAPER EXECUTION OVERRIDE
        # ==================================================
        if os.getenv("FORCE_PAPER") == "1":
            return True

        # --------------------------------------------------
        # SYSTEM PAUSE INVARIANT
        # --------------------------------------------------
        if ctx.system_paused:
            return False

        # --------------------------------------------------
        # MODE INVARIANT
        # --------------------------------------------------
        if ctx.mode != "LIVE":
            return False

        # --------------------------------------------------
        # DRY RUN INVARIANT
        # --------------------------------------------------
        if ctx.dry_run:
            return False

        # --------------------------------------------------
        # TRUST INVARIANT
        # --------------------------------------------------
        if not ctx.trust_snapshot:
            return False

        if ctx.trust_snapshot.get("in_recovery"):
            return False

        if ctx.trust_snapshot.get("in_cooldown"):
            return False

        # --------------------------------------------------
        # EQUITY INVARIANT
        # --------------------------------------------------
        if ctx.equity_snapshot is None:
            return False

        return True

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
