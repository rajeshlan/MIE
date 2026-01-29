# observability/decision_snapshot.py

import json
from pathlib import Path
from datetime import datetime


class DecisionSnapshot:
    """
    PHASE-133 — Read-only snapshot of engine decisions.
    """

    def __init__(self, base_dir="storage/observability"):
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def _path(self, name: str):
        date = datetime.utcnow().strftime("%Y%m%d")
        return self.base_dir / f"{name}_{date}.jsonl"

    def record(self, *, name: str, payload):
        """
        Appends a snapshot entry.
        """
        entry = {
            "ts": datetime.utcnow().isoformat(),
            "data": payload,
        }

        with open(self._path(name), "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
