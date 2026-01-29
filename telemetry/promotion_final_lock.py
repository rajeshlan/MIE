# telemetry/promotion_final_lock.py

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import json


@dataclass
class PromotionFinalDecision:
    allowed: bool
    reason: str


class PromotionFinalLock:
    """
    PHASE-167
    Absolute final gate before promotion.
    Read-only. No mutation. No execution.
    """

    def __init__(self, path: Path = Path("telemetry/promotion_final_lock.json")):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def evaluate(
        self,
        *,
        eligible: bool,
        armed: bool,
        safety_allowed: bool,
        warmup_ready: bool,
    ) -> PromotionFinalDecision:

        if not eligible:
            return self._deny("Eligibility failed")

        if not safety_allowed:
            return self._deny("Safety gate failed")

        if not warmup_ready:
            return self._deny("Warmup incomplete")

        if not armed:
            return self._deny("Promotion not armed")

        return self._allow("Promotion fully unlocked")

    def _deny(self, reason: str) -> PromotionFinalDecision:
        self._persist(False, reason)
        return PromotionFinalDecision(False, reason)

    def _allow(self, reason: str) -> PromotionFinalDecision:
        self._persist(True, reason)
        return PromotionFinalDecision(True, reason)

    def _persist(self, allowed: bool, reason: str):
        payload = {
            "timestamp": datetime.utcnow().isoformat(),
            "allowed": allowed,
            "reason": reason,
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
