from datetime import datetime
from pathlib import Path
import json


class PromotionDryRun:
    """
    PHASE-166
    Emits WHAT WOULD BE PROMOTED.
    No trust mutation. No execution.
    """

    def __init__(self, path: Path = Path("telemetry/promotion_dryrun.json")):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def record(
        self,
        *,
        armed: bool,
        scope: str,
        max_delta: float,
        deltas: list,
        snapshot: dict,
    ):
        payload = {
            "timestamp": datetime.utcnow().isoformat(),
            "armed": armed,
            "scope": scope,
            "max_delta": max_delta,
            "deltas_preview": deltas[:5],  # cap for safety
            "delta_count": len(deltas),
            "snapshot": snapshot,
        }

        if self.path.exists():
            try:
                data = json.loads(self.path.read_text())
                if not isinstance(data, list):
                    data = []
            except Exception:
                data = []
        else:
            data = []

        data.append(payload)
        self.path.write_text(json.dumps(data, indent=2))

    # --------------------------------------------------
    # PROMOTION ELIGIBILITY SUPPORT (Phase-194)
    # --------------------------------------------------
    def sample_count(self) -> int:
        """
        READ-ONLY metric for promotion eligibility.
        Returns number of shadow samples collected.
        """
        if hasattr(self, "deltas") and self.deltas:
            return len(self.deltas)
        return 0
