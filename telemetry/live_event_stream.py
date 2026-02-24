# telemetry/live_event_stream.py

import json
from pathlib import Path
from datetime import datetime, timezone

EVENT_FILE = Path("telemetry/live_events.jsonl")


def emit_event(event_type: str, payload: dict):
    """
    Centralized real-time event emitter.
    Writes structured JSON lines for dashboard consumption.
    """

    EVENT_FILE.parent.mkdir(parents=True, exist_ok=True)

    event = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "type": event_type,
        "payload": payload,
    }

    with EVENT_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(event) + "\n")
