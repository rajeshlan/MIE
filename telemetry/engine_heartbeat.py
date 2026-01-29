# telemetry/engine_heartbeat.py

from datetime import datetime, timezone
import json
from pathlib import Path

HEARTBEAT_FILE = Path("telemetry/engine_heartbeat.json")


def write_heartbeat(*, phase: int, status: str, timestamp: str | None = None):
    """
    Writes engine heartbeat.
    Timestamp is UTC ISO8601.
    """

    if timestamp is None:
        timestamp = datetime.now(timezone.utc).isoformat()

    payload = {
        "timestamp": timestamp,
        "phase": phase,
        "status": status,
    }

    HEARTBEAT_FILE.parent.mkdir(parents=True, exist_ok=True)

    with HEARTBEAT_FILE.open("w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
