# telemetry/engine_heartbeat.py

from datetime import datetime, timezone
import json
from pathlib import Path

HEARTBEAT_FILE = Path("telemetry/engine_heartbeat.json")

def write_heartbeat(phase: int = 0, status: str = "RUNNING", timestamp: str | None = None, mode: str = "UNKNOWN"):
    """
    Writes engine heartbeat to disk for dashboard monitoring.
    
    ✔ Flexibility: Accepts 'mode' but doesn't require it.
    ✔ Safety: Ensures the directory exists before writing.
    """

    if timestamp is None:
        timestamp = datetime.now(timezone.utc).isoformat()

    payload = {
        "timestamp": timestamp,
        "phase": phase,
        "status": status,
        "mode": mode  # Added to support the call in main.py
    }

    try:
        # Ensure telemetry folder exists
        HEARTBEAT_FILE.parent.mkdir(parents=True, exist_ok=True)

        with HEARTBEAT_FILE.open("w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)
            
    except Exception as e:
        print(f"❌ HEARTBEAT FAILURE: {e}")

# --- USAGE EXAMPLES ---
# write_heartbeat(phase=194, status="RUNNING", mode="LIVE")
# write_heartbeat()