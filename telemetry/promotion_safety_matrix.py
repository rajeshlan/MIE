# telemetry/promotion_safety_matrix.py

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import json


@dataclass
class PromotionSafetyDecision:
    allowed: bool
    reason: str
    phase: int
    timestamp: str


class PromotionSafetyMatrix:
    """
    PHASE-163
    Final immutable promotion gate.
    NO mutation. NO execution.
    """

    def __init__(self, path: Path = Path("telemetry/promotion_safety_matrix.json")):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def evaluate(
        self,
        *,
        eligibility_allowed: bool,
        warmup_ready: bool,
        learning_allowed: bool,
        trust_in_recovery: bool,
        trust_in_cooldown: bool,
        phase: int,
    ) -> PromotionSafetyDecision:

        if trust_in_recovery:
            return self._deny("Trust system in recovery", phase)

        if trust_in_cooldown:
            return self._deny("Trust system in cooldown", phase)

        if not learning_allowed:
            return self._deny("Learning not allowed", phase)

        if not eligibility_allowed:
            return self._deny("Promotion eligibility failed", phase)

        if not warmup_ready:
            return self._deny("Promotion warmup incomplete", phase)

        return self._allow("Promotion safety conditions satisfied", phase)

    # -----------------------------

    def _deny(self, reason: str, phase: int) -> PromotionSafetyDecision:
        decision = PromotionSafetyDecision(
            allowed=False,
            reason=reason,
            phase=phase,
            timestamp=datetime.utcnow().isoformat(),
        )
        self._persist(decision)
        return decision

    def _allow(self, reason: str, phase: int) -> PromotionSafetyDecision:
        decision = PromotionSafetyDecision(
            allowed=True,
            reason=reason,
            phase=phase,
            timestamp=datetime.utcnow().isoformat(),
        )
        self._persist(decision)
        return decision

    def _persist(self, decision: PromotionSafetyDecision):
        if self.path.exists():
            try:
                data = json.loads(self.path.read_text())
            except Exception:
                data = []
        else:
            data = []

        data.append(decision.__dict__)
        self.path.write_text(json.dumps(data, indent=2))
