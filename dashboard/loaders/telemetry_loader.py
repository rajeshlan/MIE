# dashboard/loaders/telemetry_loader.py

import json
from pathlib import Path
from datetime import datetime, timezone

HEARTBEAT_FILE = Path.cwd() / "telemetry" / "engine_heartbeat.json"
MAX_STALE_SECONDS = 180  # dashboard tolerance


def compute_heartbeat_age(ts: str) -> float | None:
    try:
        heartbeat_time = datetime.fromisoformat(ts)
        now = datetime.now(timezone.utc)
        return (now - heartbeat_time).total_seconds()
    except Exception:
        return None


def load_engine_heartbeat():
    if not HEARTBEAT_FILE.exists():
        return None

    try:
        with HEARTBEAT_FILE.open() as f:
            data = json.load(f)
    except Exception:
        return None

    age = compute_heartbeat_age(data.get("timestamp"))
    data["age_seconds"] = age
    data["is_alive"] = age is not None and age < MAX_STALE_SECONDS

    return data


# ======================================
# BACKWARD-COMPATIBLE TELEMETRY LOADER
# ======================================
def load_telemetry():
    """
    Backward-compatible loader.
    Currently returns empty telemetry until
    signal_distribution is reintroduced.
    """
    return {}
