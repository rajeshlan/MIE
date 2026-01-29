# signals/state/opportunity_cooldown.py

from datetime import datetime, timedelta
from pathlib import Path
import json

COOLDOWN_SECONDS = 5 * 60  # 5 minutes


class OpportunityCooldown:
    """
    Time-based cooldown per (symbol, side, regime).
    Prevents repeated resurfacing of the same opportunity.
    """

    def __init__(self, path: Path):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.store = self._load()

    def _load(self):
        if self.path.exists():
            try:
                return json.loads(self.path.read_text())
            except Exception:
                pass
        return {}

    def _save(self):
        self.path.write_text(json.dumps(self.store, indent=2))

    def _key(self, decision: dict) -> str:
        return f"{decision.get('symbol')}|{decision.get('side')}|{decision.get('regime')}"

    def is_blocked(self, decision: dict) -> bool:
        key = self._key(decision)
        last_ts = self.store.get(key)

        if not last_ts:
            return False

        last_time = datetime.fromisoformat(last_ts)
        if datetime.utcnow() - last_time < timedelta(seconds=COOLDOWN_SECONDS):
            return True

        return False

    def record(self, decision: dict):
        key = self._key(decision)
        self.store[key] = datetime.utcnow().isoformat()
        self._save()
