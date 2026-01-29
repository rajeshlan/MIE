# telemetry/promotion_safety.py

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import json


@dataclass
class PromotionSafetyResult:
    allowed: bool
    reason: str


class PromotionSafety:
    """
    PHASE-164
    Final immutable safety gate before ANY promotion logic.
    Read-only. No side effects.
    """

    def __init__(self, path: Path = Path("telemetry/promotion_safety.json")):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def evaluate(
        self,
        *,
        learning_allowed: bool,
        eligibility_allowed: bool,
        warmup_ready: bool,
        shadow_delta_allowed: bool,
    ) -> PromotionSafetyResult:

        if not learning_allowed:
            return PromotionSafetyResult(False, "Learning not allowed")

        if not eligibility_allowed:
            return PromotionSafetyResult(False, "Promotion eligibility denied")

        if not warmup_ready:
            return PromotionSafetyResult(False, "Promotion warmup incomplete")

        if not shadow_delta_allowed:
            return PromotionSafetyResult(False, "Shadow delta audit failed")

        return PromotionSafetyResult(True, "Promotion safety gate passed")

    def record(self, result: PromotionSafetyResult, snapshot: dict):
        payload = {
            "timestamp": datetime.utcnow().isoformat(),
            "allowed": result.allowed,
            "reason": result.reason,
            "snapshot": snapshot,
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
