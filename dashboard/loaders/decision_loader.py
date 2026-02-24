# dashboard/loaders/decision_loader.py

from pathlib import Path
import json
from datetime import datetime

DECISION_FILES = [
    "logs/decisions.replay.jsonl",
    "logs/decisions.live.jsonl",
]


def _parse_ts(value: str):
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except Exception:
        return datetime.min


def load_latest_decisions(limit: int = 50) -> list[dict]:
    """
    Load latest normalized decisions from replay + live logs.
    Returns most recent decisions first.
    """

    decisions: list[dict] = []

    for file in DECISION_FILES:
        path = Path(file)
        if not path.exists():
            continue

        with path.open("r", encoding="utf-8") as f:
            for line in f:
                try:
                    record = json.loads(line)
                    if isinstance(record, dict):
                        decisions.append(record)
                except json.JSONDecodeError:
                    continue

    decisions.sort(
        key=lambda d: _parse_ts(d.get("timestamp", "")),
        reverse=True,
    )

    return decisions[:limit]
