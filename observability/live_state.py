from datetime import datetime
from pathlib import Path
import json


class LiveStateMirror:
    """
    PHASE-134 — Single source of truth for LIVE engine state
    Overwritten every scan
    """

    def __init__(self, base_dir="storage/observability"):
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self.path = self.base_dir / "live_state.json"

    def write(self, state: dict):
        payload = {
            "ts": datetime.utcnow().isoformat(),
            **state,
        }

        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)
