# analytics/wait_store.py

import json
from pathlib import Path
from datetime import datetime, timedelta

BASE_DIR = Path("analytics")
BASE_DIR.mkdir(exist_ok=True)

FILE_PATH = BASE_DIR / "wait_store.json"


class WaitStore:
    """
    Persistent WAIT state store.

    Key format:
    symbol|timeframe|strategy
    """

    MAX_WAIT_MINUTES = 30  # PHASE-43.4

    def __init__(self):
        self.data = self._load()

    # --------------------------------------------------
    # INTERNALS
    # --------------------------------------------------
    def _load(self):
        if not FILE_PATH.exists():
            return {}

        try:
            with FILE_PATH.open("r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}

    def _save(self):
        try:
            with FILE_PATH.open("w", encoding="utf-8") as f:
                json.dump(self.data, f, indent=2, default=str)
        except Exception:
            pass

    def _key(self, symbol, timeframe, strategy):
        return f"{symbol}|{timeframe}|{strategy}"

    # --------------------------------------------------
    # PUBLIC API
    # --------------------------------------------------
    def add(self, payload: dict):
        key = self._key(
            payload["symbol"],
            payload["timeframe"],
            payload["strategy"],
        )

        payload = {
            **payload,
            "created_at": payload.get(
                "created_at",
                datetime.utcnow().isoformat(),
            ),
        }

        self.data[key] = payload
        self._save()

    def get_active(self, symbol: str, timeframe: str):
        """
        Return active WAITs for a symbol + timeframe
        (pipeline-compatible)
        """
        results = []

        for key, wait in self.data.items():
            if (
                wait.get("symbol") == symbol
                and wait.get("timeframe") == timeframe
            ):
                results.append(wait)

        return results

    # --------------------------------------------------
    # PHASE-43.4 — EXPIRE OLD WAIT STATES
    # --------------------------------------------------
    def expire_old(self):
        """
        Remove WAITs older than MAX_WAIT_MINUTES.
        Returns list of expired WAIT payloads.
        """

        now = datetime.utcnow()
        expired = []

        for key, wait in list(self.data.items()):
            try:
                created = datetime.fromisoformat(wait["created_at"])
            except Exception:
                continue

            age = now - created
            if age >= timedelta(minutes=self.MAX_WAIT_MINUTES):
                wait["expired_at"] = now.isoformat()
                wait["wait_age_minutes"] = int(age.total_seconds() / 60)
                expired.append(wait)
                self.data.pop(key, None)

        if expired:
            self._save()

        return expired
