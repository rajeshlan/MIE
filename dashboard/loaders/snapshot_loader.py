import json
from pathlib import Path

SNAPSHOT_FILE = Path("logs/snapshots.jsonl")

def load_latest_snapshots(limit=50):
    if not SNAPSHOT_FILE.exists():
        return []

    with SNAPSHOT_FILE.open() as f:
        lines = f.readlines()[-limit:]

    snapshots = []
    for line in lines:
        try:
            snapshots.append(json.loads(line))
        except Exception:
            continue

    return snapshots
