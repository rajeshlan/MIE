# telemetry/signal_distribution.py

import json
from datetime import datetime
from pathlib import Path

LOG_PATH = Path("logs/signal_distribution.jsonl")
LOG_PATH.parent.mkdir(exist_ok=True)


def log_signal_distribution(payload: dict):
    payload["timestamp"] = datetime.utcnow().isoformat()

    with open(LOG_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(payload) + "\n")
