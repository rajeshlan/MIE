import json
from pathlib import Path
from datetime import datetime, timedelta

CONTEXT_FILE = Path("alerts/alert_context.json")
COOLDOWN_MINUTES = 10
PRICE_DELTA_PCT = 0.3
RR_DELTA = 0.25
CONF_DELTA = 0.1


class AlertContextStore:
    def __init__(self):
        self.path = CONTEXT_FILE
        self.data = self._load()

    def _load(self):
        if self.path.exists():
            return json.loads(self.path.read_text())
        return {}

    def _save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.data, indent=2))

    def key(self, payload: dict):
        return "|".join([
            payload["symbol"],
            payload["timeframe"],
            payload["strategy"],
            payload["signal"],
        ])

    def should_realert(self, payload: dict) -> bool:
        key = self.key(payload)
        now = datetime.utcnow()

        last = self.data.get(key)
        if not last:
            return True

        last_time = datetime.fromisoformat(last["timestamp"])
        if now - last_time < timedelta(minutes=COOLDOWN_MINUTES):
            return False

        price_move = abs(payload["entry"] - last["entry"]) / last["entry"] * 100
        if price_move >= PRICE_DELTA_PCT:
            return True

        if payload["rr"] >= last["rr"] + RR_DELTA:
            return True

        if payload["confidence"] >= last["confidence"] + CONF_DELTA:
            return True

        return False

    def record(self, payload: dict):
        key = self.key(payload)
        self.data[key] = {
            "timestamp": datetime.utcnow().isoformat(),
            "entry": payload["entry"],
            "rr": payload["rr"],
            "confidence": payload["confidence"],
        }
        self._save()
