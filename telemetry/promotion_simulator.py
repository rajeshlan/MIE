# telemetry/promotion_simulator.py

from datetime import datetime
from pathlib import Path
import json


class PromotionSimulator:
    """
    PHASE-170
    Simulates promotion effects WITHOUT mutation.
    """

    def __init__(self, path: Path = Path("telemetry/promotion_simulation.json")):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def simulate(
        self,
        *,
        trust_snapshot: dict,
        deltas: list[dict],
        scope: str,
        allowed: bool,
        reason: str,
    ):
        """
        Records what WOULD happen if promotion were applied.
        """

        payload = {
            "timestamp": datetime.utcnow().isoformat(),
            "allowed": allowed,
            "reason": reason,
            "scope": scope,
            "delta_count": len(deltas),
            "deltas": deltas,
            "trust_snapshot_keys": list(trust_snapshot.keys()),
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
