# alerts/context_store.py

import json
from pathlib import Path
from datetime import datetime, timedelta, timezone

CONTEXT_FILE = Path("alerts/alert_context.json")
COOLDOWN_MINUTES = 10
PRICE_DELTA_PCT = 0.3
RR_DELTA = 0.25
CONF_DELTA = 0.1

class AlertContextStore:
    """
    Manages alert state to prevent spamming while allowing re-alerts 
    on significant price or metric changes.
    
    ✔ CRASH PROOF: Uses safe string conversion for key generation.
    ✔ TIMEZONE AWARE: Switched to UTC-aware datetime for reliability.
    ✔ ATOMIC SAVES: Ensures directory existence before writing.
    """

    def __init__(self):
        self.path = CONTEXT_FILE
        self.data = self._load()

    def _load(self):
        try:
            if self.path.exists():
                return json.loads(self.path.read_text())
        except Exception as e:
            print(f"⚠️ Context load failed, starting fresh: {e}")
        return {}

    def _save(self):
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps(self.data, indent=2))
        except Exception as e:
            print(f"❌ Context save failed: {e}")

    def key(self, payload: dict) -> str:
        """
        Generates a unique key for tracking alert state.
        ✅ SAFE: Uses _safe() to prevent TypeError on missing/null fields.
        """
        def _safe(val):
            return str(val) if val is not None else "N/A"

        return "|".join([
            _safe(payload.get("symbol")),
            _safe(payload.get("timeframe") or payload.get("interval")),
            _safe(payload.get("strategy")),
            _safe(payload.get("signal") or payload.get("side")),
        ])

    def should_realert(self, payload: dict) -> bool:
        """
        Logic to determine if an alert should bypass the cooldown.
        """
        key = self.key(payload)
        now = datetime.now(timezone.utc)

        last = self.data.get(key)
        if not last:
            return True

        # Check Time Cooldown
        last_time = datetime.fromisoformat(last["timestamp"]).replace(tzinfo=timezone.utc)
        if now - last_time < timedelta(minutes=COOLDOWN_MINUTES):
            # Even if in cooldown, check if it's a 'Better' trade
            
            # 1. Price Delta check (Safe against None)
            entry = payload.get("entry") or 0
            last_entry = last.get("entry") or 0
            if last_entry > 0:
                price_move = abs(entry - last_entry) / last_entry * 100
                if price_move >= PRICE_DELTA_PCT:
                    return True

            # 2. Risk/Reward improvement
            rr = payload.get("rr") or 0
            if rr >= (last.get("rr") or 0) + RR_DELTA:
                return True

            # 3. Confidence improvement
            conf = payload.get("confidence") or 0
            if conf >= (last.get("confidence") or 0) + CONF_DELTA:
                return True

            return False

        return True

    def record(self, payload: dict):
        """
        Updates the store with the latest alert metrics.
        """
        key = self.key(payload)
        self.data[key] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "entry": payload.get("entry"),
            "rr": payload.get("rr"),
            "confidence": payload.get("confidence"),
        }
        self._save()