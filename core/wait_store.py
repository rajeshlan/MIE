# core/wait_store.py

import json
from pathlib import Path
from datetime import datetime, timedelta

WAIT_DIR = Path("analytics")
WAIT_DIR.mkdir(exist_ok=True)

WAIT_FILE = WAIT_DIR / "wait_store.json"


class WaitStore:
    """
    Persistent WAIT-state memory.
    One WAIT per (symbol, timeframe, strategy).
    """

    MAX_WAIT_AGE_MINUTES = 30  # Phase-43.2 default

    def __init__(self, mode="REPLAY"):
        self.mode = mode
        self.waits = {}
        self._load()

    # --------------------------------------------------
    # LOAD / SAVE
    # --------------------------------------------------
    def _load(self):
        if not WAIT_FILE.exists():
            return

        try:
            with WAIT_FILE.open("r") as f:
                self.waits = json.load(f)
        except Exception:
            self.waits = {}

    def _save(self):
        if self.mode != "REPLAY":
            return  # LIVE is read-only

        with WAIT_FILE.open("w") as f:
            json.dump(self.waits, f, indent=2)

    # --------------------------------------------------
    # REGISTER WAIT
    # --------------------------------------------------
    def register(self, decision: dict, reason: str):
        key = self._key(decision)

        self.waits[key] = {
            "symbol": decision["symbol"],
            "timeframe": decision["timeframe"],
            "strategy": decision["strategy"],
            "regime": decision.get("regime"),
            "confidence": decision.get("confidence"),
            "price": decision.get("price"),
            "reason": reason,
            "created_at": datetime.utcnow().isoformat(),
        }

        self._save()

    # --------------------------------------------------
    # FETCH ACTIVE WAITS
    # --------------------------------------------------
    def get_active(self, symbol, timeframe):
        now = datetime.utcnow()
        active = []

        for key, w in list(self.waits.items()):
            created = datetime.fromisoformat(w["created_at"])
            age_min = (now - created).total_seconds() / 60

            if age_min > self.MAX_WAIT_AGE_MINUTES:
                # expire
                del self.waits[key]
                continue

            if w["symbol"] == symbol and w["timeframe"] == timeframe:
                w["wait_age"] = round(age_min, 2)
                active.append(w)

        self._save()
        return active

    # --------------------------------------------------
    # UTIL
    # --------------------------------------------------
    def _key(self, d):
        return f"{d['symbol']}|{d['timeframe']}|{d['strategy']}"
