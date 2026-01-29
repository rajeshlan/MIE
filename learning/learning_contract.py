from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import json


@dataclass
class LearningContract:
    allowed: bool
    reason: str
    scope: str
    max_delta: float
    reversible: bool
    created_at: str


class LearningContractBuilder:
    """
    PHASE-145
    Defines WHAT learning is allowed to touch.
    No learning logic here.
    """

    def __init__(
        self,
        max_trust_delta: float = 0.05,
        reversible: bool = True,
        path: Path = Path("telemetry/learning_contracts.json"),
    ):
        self.max_trust_delta = max_trust_delta
        self.reversible = reversible
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def build(self, *, readiness_allowed: bool, readiness_reason: str) -> LearningContract:
        if not readiness_allowed:
            contract = LearningContract(
                allowed=False,
                reason=f"Learning blocked: {readiness_reason}",
                scope="NONE",
                max_delta=0.0,
                reversible=False,
                created_at=datetime.utcnow().isoformat(),
            )
        else:
            contract = LearningContract(
                allowed=True,
                reason="Learning permitted under strict bounds",
                scope="strategy_regime_only",
                max_delta=self.max_trust_delta,
                reversible=self.reversible,
                created_at=datetime.utcnow().isoformat(),
            )

        self._persist(contract)
        return contract

    def _persist(self, contract: LearningContract):
        payload = {
            "timestamp": datetime.utcnow().isoformat(),
            **contract.__dict__,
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
