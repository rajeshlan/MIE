# execution/execution_freeze.py

from dataclasses import dataclass
from datetime import datetime
import uuid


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
        )

    @staticmethod
    def allow_execution(ctx: ExecutionContext) -> bool:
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

        # 🔧 FIXED: recovery assertion must be LIVE-only
        if ctx.mode == "LIVE" and ctx.trust_snapshot.get("in_recovery"):
            raise RuntimeError("FATAL: LIVE execution attempted during recovery")

        # 🔧 FIXED: cooldown assertion must be LIVE-only
        if ctx.mode == "LIVE" and ctx.trust_snapshot.get("in_cooldown"):
            raise RuntimeError("FATAL: LIVE execution attempted during cooldown")
