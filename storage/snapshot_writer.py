# storage/snapshot_writer.py

import json
from pathlib import Path
from datetime import datetime


SNAPSHOT_DIR = Path("snapshots")
SNAPSHOT_DIR.mkdir(exist_ok=True)


def _json_safe(value):
    """
    Convert non-serializable objects into JSON-safe values.
    """
    if value is None:
        return None

    # Enums, custom classes, etc.
    if hasattr(value, "name"):
        return value.name

    return value


def write_snapshot(decision: dict):
    """
    Persist a JSON-safe snapshot of the decision.
    """

    snapshot = {}

    for key, value in decision.items():
        snapshot[key] = _json_safe(value)

    # always add write time
    snapshot["_snapshot_at"] = datetime.utcnow().isoformat()

    path = SNAPSHOT_DIR / f"{decision['symbol']}.json"

    with path.open("w", encoding="utf-8") as f:
        json.dump(snapshot, f, indent=2)
