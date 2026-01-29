# telemetry/promotion_review.py

from dataclasses import dataclass, asdict
from datetime import datetime
import json
from pathlib import Path


@dataclass
class PromotionReviewSnapshot:
    timestamp: str
    eligible: bool
    reason: str
    closed_trades: int
    shadow_samples: int
    in_recovery: bool
    in_cooldown: bool
    starvation: bool
    phase: int


class PromotionReview:
    """
    PHASE-160
    Read-only promotion review snapshot.
    NO mutation. NO execution. NO learning.
    """

    def __init__(self, path: Path = Path("telemetry/promotion_review.json")):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def record(
        self,
        *,
        phase: int,
        eligibility,
        closed_trades: int,
        shadow_samples: int,
        in_recovery: bool,
        in_cooldown: bool,
        starvation: bool,
    ):
        snapshot = PromotionReviewSnapshot(
            timestamp=datetime.utcnow().isoformat(),
            eligible=eligibility.eligible,
            reason=eligibility.reason,
            closed_trades=closed_trades,
            shadow_samples=shadow_samples,
            in_recovery=in_recovery,
            in_cooldown=in_cooldown,
            starvation=starvation,
            phase=phase,
        )

        if self.path.exists():
            try:
                data = json.loads(self.path.read_text())
            except Exception:
                data = []
        else:
            data = []

        data.append(asdict(snapshot))
        self.path.write_text(json.dumps(data, indent=2))
