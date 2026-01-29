# telemetry/revival_events.py

from datetime import datetime
from pathlib import Path
import json


class RevivalEventLogger:
    """
    PHASE-136
    Tracks revival-based approvals for later analysis.
    """

    def __init__(self, path: Path = Path("telemetry/revival_events.json")):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def record(
        self,
        *,
        symbol: str,
        strategy: str,
        regime: str,
        confidence_before: float,
        confidence_after: float,
        reason: str,
    ):
        payload = {
            "timestamp": datetime.utcnow().isoformat(),
            "symbol": symbol,
            "strategy": strategy,
            "regime": regime,
            "confidence_before": round(confidence_before, 4),
            "confidence_after": round(confidence_after, 4),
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
