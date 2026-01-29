# observability/intent_snapshot.py

import json
from pathlib import Path
from datetime import datetime


class IntentSnapshot:
    """
    PHASE-133 — ExecutionIntent visibility (pre-execution).
    """

    def __init__(self, base_dir="storage/observability"):
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def _path(self):
        date = datetime.utcnow().strftime("%Y%m%d")
        return self.base_dir / f"execution_intents_{date}.jsonl"

    def record(self, intent):
        entry = {
            "ts": datetime.utcnow().isoformat(),
            "intent": vars(intent),
        }

        with open(self._path(), "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
