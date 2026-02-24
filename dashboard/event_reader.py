import json
from pathlib import Path

EVENT_FILE = Path("telemetry/live_events.jsonl")

def load_recent_events(limit=200):
    if not EVENT_FILE.exists():
        return []

    with EVENT_FILE.open("r", encoding="utf-8") as f:
        lines = f.readlines()

    events = []
    for line in lines[-limit:]:
        try:
            events.append(json.loads(line))
        except Exception:
            continue

    return list(reversed(events))
