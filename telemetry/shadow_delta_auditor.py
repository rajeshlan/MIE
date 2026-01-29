# file: telemetry/shadow_delta_auditor.py

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import json


# ==================================================
# AUDIT RESULT STRUCT
# ==================================================
@dataclass
class DeltaAuditResult:
    allowed: bool
    reason: str
    total_deltas: int
    max_delta_seen: float


# ==================================================
# SHADOW DELTA AUDITOR
# ==================================================
class ShadowDeltaAuditor:
    """
    PHASE-152
    Validates shadow learning deltas before they can
    ever be considered for real trust mutation.

    IMPORTANT:
    This auditor is SNAPSHOT-ONLY by design.
    It must NEVER access or mutate live trust state.
    """

    # -------------------------------
    # HARD SAFETY LIMITS
    # -------------------------------
    MAX_SINGLE_DELTA = 0.05      # max trust change per item
    MAX_TOTAL_DELTAS = 10        # max number of deltas per run

    def __init__(self, path: Path = Path("telemetry/shadow_delta_audit.json")):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def audit(self, *, deltas: list[dict]) -> DeltaAuditResult:
        """
        Audit proposed shadow deltas.

        NOTE:
        This function operates purely on provided delta data.
        No trust store access is permitted or required.
        """

        if not deltas:
            result = DeltaAuditResult(
                allowed=False,
                reason="No deltas to audit",
                total_deltas=0,
                max_delta_seen=0.0,
            )
            self._record(result)
            return result

        max_delta_seen = max(abs(d.get("delta", 0.0)) for d in deltas)

        if len(deltas) > self.MAX_TOTAL_DELTAS:
            result = DeltaAuditResult(
                allowed=False,
                reason="Too many deltas in single cycle",
                total_deltas=len(deltas),
                max_delta_seen=max_delta_seen,
            )
            self._record(result)
            return result

        if max_delta_seen > self.MAX_SINGLE_DELTA:
            result = DeltaAuditResult(
                allowed=False,
                reason="Delta exceeds maximum safe limit",
                total_deltas=len(deltas),
                max_delta_seen=max_delta_seen,
            )
            self._record(result)
            return result

        result = DeltaAuditResult(
            allowed=True,
            reason="All deltas within safe bounds",
            total_deltas=len(deltas),
            max_delta_seen=max_delta_seen,
        )

        self._record(result)
        return result

    # ==================================================
    # TELEMETRY
    # ==================================================
    def _record(self, result: DeltaAuditResult):
        payload = {
            "timestamp": datetime.utcnow().isoformat(),
            "allowed": result.allowed,
            "reason": result.reason,
            "total_deltas": result.total_deltas,
            "max_delta_seen": result.max_delta_seen,
        }

        if self.path.exists():
            try:
                data = json.loads(self.path.read_text())
            except Exception:
                data = []
        else:
            data = []

        data.append(payload)
        self.path.write_text(json.dumps(data, indent=2))
