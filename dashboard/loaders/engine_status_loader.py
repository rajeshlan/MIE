import json
from pathlib import Path
from datetime import datetime, timezone

HEARTBEAT_FILE = Path("telemetry/engine_heartbeat.json")

def load_engine_status():
    if not HEARTBEAT_FILE.exists():
        return {"state": "DEAD"}

    data = json.loads(HEARTBEAT_FILE.read_text())

    ts = datetime.fromisoformat(data["timestamp"])
    age = (datetime.now(timezone.utc) - ts).total_seconds()

    if age < 120:
        state = "LIVE"
    elif age < 300:
        state = "STALLED"
    else:
        state = "DEAD"

    return {
        "state": state,
        "last_seen": ts.isoformat(),
        "phase": data.get("phase"),
    }
