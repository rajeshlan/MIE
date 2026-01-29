# telemetry/confidence_performance.py

from collections import defaultdict
from datetime import datetime
from pathlib import Path
import json


class ConfidencePerformanceTracker:
    """
    PHASE-138
    Tracks realized PnL by confidence bucket (read-only).
    """

    def __init__(self, path: Path = Path("telemetry/confidence_performance.json")):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def record_exit(self, *, confidence: float, pnl: float):
        bucket = round(confidence, 2)

        entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "confidence": bucket,
            "pnl": round(pnl, 4),
            "win": pnl > 0,
        }

        if self.path.exists():
            try:
                data = json.loads(self.path.read_text())
            except Exception:
                data = []
        else:
            data = []

        data.append(entry)
        self.path.write_text(json.dumps(data, indent=2))
