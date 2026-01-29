# telemetry/promotion_eligibility.py

from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
import json


# ==================================================
# RESULT OBJECT
# ==================================================
@dataclass
class PromotionEligibilityResult:
    eligible: bool
    reason: str


# ==================================================
# PROMOTION ELIGIBILITY (READ-ONLY)
# ==================================================
class PromotionEligibility:
    """
    PHASE-159
    Read-only eligibility envelope for shadow promotion.

    ✔ NO trust mutation
    ✔ NO execution side-effects
    ✔ Telemetry only
    """

    MIN_CLOSED_TRADES = 25
    MIN_SHADOW_SAMPLES = 10
    PROMOTION_COOLDOWN_HOURS = 24

    def __init__(
        self,
        *,
        last_promotion_ts: datetime | None = None,
        audit_path: Path = Path("telemetry/promotion_audit.json"),
    ):
        self.last_promotion_ts = last_promotion_ts
        self.audit_path = audit_path
        self.audit_path.parent.mkdir(parents=True, exist_ok=True)

    # --------------------------------------------------
    # CORE EVALUATION
    # --------------------------------------------------
    def evaluate(
        self,
        *,
        closed_trades: int,
        shadow_samples: int,
        in_recovery: bool,
        in_cooldown: bool,
        starvation: bool,
    ) -> PromotionEligibilityResult:

        if in_recovery:
            result = PromotionEligibilityResult(False, "System in recovery")

        elif in_cooldown:
            result = PromotionEligibilityResult(False, "System in cooldown")

        elif starvation:
            result = PromotionEligibilityResult(False, "Market starvation")

        elif closed_trades < self.MIN_CLOSED_TRADES:
            result = PromotionEligibilityResult(False, "Insufficient closed trades")

        elif shadow_samples < self.MIN_SHADOW_SAMPLES:
            result = PromotionEligibilityResult(False, "Insufficient shadow samples")

        elif self.last_promotion_ts:
            delta = datetime.utcnow() - self.last_promotion_ts
            if delta < timedelta(hours=self.PROMOTION_COOLDOWN_HOURS):
                result = PromotionEligibilityResult(
                    False, "Promotion cooldown active"
                )
            else:
                result = PromotionEligibilityResult(
                    True, "Eligible for promotion consideration"
                )

        else:
            result = PromotionEligibilityResult(
                True, "Eligible for promotion consideration"
            )

        self._record(result)
        return result

    # --------------------------------------------------
    # TELEMETRY (APPEND-ONLY)
    # --------------------------------------------------
    def _record(self, result: PromotionEligibilityResult):
        entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "eligible": result.eligible,
            "reason": result.reason,
        }

        if self.audit_path.exists():
            try:
                data = json.loads(self.audit_path.read_text())
            except Exception:
                data = []
        else:
            data = []

        data.append(entry)
        self.audit_path.write_text(json.dumps(data, indent=2))
