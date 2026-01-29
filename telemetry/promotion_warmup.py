# telemetry/promotion_warmup.py

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import json


@dataclass
class PromotionWarmupState:
    consecutive_eligible: int
    threshold: int
    ready: bool


class PromotionWarmupCounter:
    """
    PHASE-162
    Requires N consecutive eligible promotion scans
    before promotion can be considered.
    NO mutation. NO side-effects.
    """

    def __init__(
        self,
        *,
        threshold: int = 5,
        path: Path = Path("telemetry/promotion_warmup.json"),
    ):
        self.threshold = threshold
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def _load(self) -> int:
        if not self.path.exists():
            return 0
        try:
            data = json.loads(self.path.read_text())
            return int(data.get("consecutive_eligible", 0))
        except Exception:
            return 0

    def _save(self, count: int):
        payload = {
            "timestamp": datetime.utcnow().isoformat(),
            "consecutive_eligible": count,
            "threshold": self.threshold,
            "ready": count >= self.threshold,
        }
        self.path.write_text(json.dumps(payload, indent=2))

    def update(self, *, eligible: bool) -> PromotionWarmupState:
        count = self._load()

        if eligible:
            count += 1
        else:
            count = 0

        self._save(count)

        return PromotionWarmupState(
            consecutive_eligible=count,
            threshold=self.threshold,
            ready=count >= self.threshold,
        )
