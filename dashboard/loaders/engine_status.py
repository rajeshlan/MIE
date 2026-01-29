# dashboard/loaders/engine_status.py

import json
from pathlib import Path
from datetime import datetime, timezone

HEARTBEAT_TTL = 120  # seconds
HEARTBEAT_FILE = Path("telemetry/engine_heartbeat.json")


def get_engine_status():
    if not HEARTBEAT_FILE.exists():
        return {
            "alive": False,
            "reason": "heartbeat missing",
            "age": None,
            "phase": None,
        }

    try:
        data = json.loads(HEARTBEAT_FILE.read_text())
    except Exception:
        return {
            "alive": False,
            "reason": "heartbeat unreadable",
            "age": None,
            "phase": None,
        }

    ts = data.get("timestamp")
    phase = data.get("phase")

    if not ts:
        return {
            "alive": False,
            "reason": "timestamp missing",
            "age": None,
            "phase": phase,
        }

    heartbeat_time = datetime.fromisoformat(ts)
    now = datetime.now(timezone.utc)
    age = (now - heartbeat_time).total_seconds()

    if age > HEARTBEAT_TTL:
        return {
            "alive": False,
            "reason": f"heartbeat stale ({int(age)}s)",
            "age": age,
            "phase": phase,
        }

    return {
        "alive": True,
        "reason": "heartbeat fresh",
        "age": age,
        "phase": phase,
    }
