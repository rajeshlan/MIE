# core/snapshot_store.py

import json
from datetime import datetime
from pathlib import Path

SNAPSHOT_FILE = Path("data/decision_snapshots.jsonl")
SNAPSHOT_FILE.parent.mkdir(exist_ok=True)


def store_snapshot(decision: dict):
    if not isinstance(decision, dict):
        return

    snapshot = {
        "timestamp": datetime.utcnow().isoformat(),
        "symbol": decision.get("symbol"),
        "timeframe": decision.get("timeframe"),
        "signal": decision.get("signal"),
        "approved": decision.get("approved"),
        "verdict": str(decision.get("verdict")),
        "confidence": decision.get("confidence"),
        "setup_grade": decision.get("setup_grade"),

        # ✅ ENUM → STRING (SAFE, CANONICAL)
        "regime": (
            decision.get("regime").value
            if hasattr(decision.get("regime"), "value")
            else decision.get("regime")
        ),

        "notes": decision.get("notes", []),
    }

    with SNAPSHOT_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(snapshot) + "\n")


def get_snapshots(limit: int | None = None):
    if not SNAPSHOT_FILE.exists():
        return []

    with SNAPSHOT_FILE.open("r", encoding="utf-8") as f:
        lines = f.readlines()

    snapshots = [json.loads(line) for line in lines]
    return snapshots[-limit:] if limit else snapshots
