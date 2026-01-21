# alerts/throttle_store.py

import json
from pathlib import Path
from datetime import datetime, timedelta


STORE_PATH = Path("alerts/alert_throttle.json")
STORE_PATH.parent.mkdir(exist_ok=True)


class AlertThrottleStore:
    """
    Prevents alert spam by deduplicating alerts
    for the same symbol/strategy within a time window.
    """

    WINDOW_MINUTES = 30

    def __init__(self):
        self.store = self._load()

    # --------------------------------------------------
    # 🧠 SAFE ATTRIBUTE ACCESS (dict OR object)
    # --------------------------------------------------
    def _get(self, alert, key, default=None):
        if isinstance(alert, dict):
            return alert.get(key, default)
        return getattr(alert, key, default)

    # --------------------------------------------------
    # 🔑 FINGERPRINT
    # --------------------------------------------------
    def fingerprint(self, alert) -> str:
        return "|".join([
            str(self._get(alert, "symbol", "NA")),
            str(self._get(alert, "timeframe", "NA")),
            str(self._get(alert, "strategy", "NA")),
            str(self._get(alert, "verdict", "NA")),
        ])

    # --------------------------------------------------
    # 🚦 SHOULD EMIT?
    # --------------------------------------------------
    def should_emit(self, alert) -> bool:
        key = self.fingerprint(alert)
        now = datetime.utcnow()

        last = self.store.get(key)
        if last:
            last_time = datetime.fromisoformat(last)
            if now - last_time < timedelta(minutes=self.WINDOW_MINUTES):
                return False

        self.store[key] = now.isoformat()
        self._save()
        return True

    # --------------------------------------------------
    # 💾 STORAGE
    # --------------------------------------------------
    def _load(self):
        if STORE_PATH.exists():
            try:
                return json.loads(STORE_PATH.read_text())
            except Exception:
                pass
        return {}

    def _save(self):
        try:
            STORE_PATH.write_text(json.dumps(self.store, indent=2))
        except Exception:
            pass
