# dashboard/loaders/snapshot_loader.py

import json
from pathlib import Path
from datetime import datetime, timezone

SNAPSHOT_FILE = Path("logs/snapshots.jsonl")

# ===============================
# PHASE-183 — SCAN FRESHNESS
# ===============================
SCAN_TTL = 180  # seconds


def scan_is_fresh(latest_ts):
    if not latest_ts:
        return False

    now = datetime.now(timezone.utc)
    age = (now - latest_ts).total_seconds()
    return age < SCAN_TTL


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
