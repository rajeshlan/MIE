# telemetry/signal_distribution.py

import json
from datetime import datetime
from pathlib import Path
from collections import defaultdict


# ==================================================
# STREAMING / APPEND-ONLY LOG (UNCHANGED CONCEPT)
# ==================================================
LOG_PATH = Path("logs/signal_distribution.jsonl")
LOG_PATH.parent.mkdir(exist_ok=True)


def log_signal_distribution(payload: dict):
    """
    Append-only JSONL logger.

    Designed for:
    - streaming
    - tail -f
    - low-latency observability
    """
    payload["timestamp"] = datetime.utcnow().isoformat()

    with open(LOG_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(payload) + "\n")


# ==================================================
# STRUCTURED TIME-SERIES DISTRIBUTION (UPGRADE)
# ==================================================
class SignalDistribution:
    """
    Aggregated signal distribution tracker.

    Designed for:
    - historical analysis
    - dashboards
    - regime / strategy balance inspection
    """

    def __init__(self, path: Path = Path("telemetry/signal_distribution.json")):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def record(self, decisions: list[dict]):
        """
        Record distribution snapshot for a batch of decisions.
        """
        dist = defaultdict(int)

        for d in decisions:
            key = f"{d.get('strategy')}|{d.get('regime')}|{d.get('side')}"
            dist[key] += 1

        payload = {
            "timestamp": datetime.utcnow().isoformat(),
            "distribution": dict(dist),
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
