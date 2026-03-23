import json
import os
import tempfile
import time
from pathlib import Path
from datetime import datetime, timezone
from threading import Lock


DECISION_FILE = Path("telemetry/decision_log.json")
_LOCK = Lock()
MAX_DECISIONS = 300


# ==================================================
# 🧠 ULTRA-PRO ATOMIC WRITE (Windows-Safe)
# ==================================================
def atomic_write(path, data, retries=5, delay=0.2):
    directory = os.path.dirname(path)
    os.makedirs(directory, exist_ok=True)

    fd, temp_name = tempfile.mkstemp(dir=directory)

    try:
        with os.fdopen(fd, "w") as tmp:
            json.dump(data, tmp, indent=2)

        for attempt in range(retries):
            try:
                os.replace(temp_name, path)
                return
            except PermissionError:
                time.sleep(delay)

        print(f"⚠️ atomic_write failed after {retries} retries")

    finally:
        if os.path.exists(temp_name):
            try:
                os.remove(temp_name)
            except Exception:
                pass


class DecisionJournal:

    @staticmethod
    def _load():
        if not DECISION_FILE.exists():
            return []

        try:
            return json.loads(DECISION_FILE.read_text())
        except Exception:
            return []

    @classmethod
    def record(cls, decision: dict):
        with _LOCK:
            entries = cls._load()

            entry = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "symbol": decision.get("symbol"),
                "timeframe": decision.get("timeframe"),
                "strategy": decision.get("strategy"),
                "signal": decision.get("signal"),
                "verdict": decision.get("verdict"),
                "confidence": decision.get("confidence"),
                "setup_grade": decision.get("setup_grade"),
                "regime": decision.get("regime"),
                "approved": decision.get("approved"),
                "block_reason": decision.get("block_reason"),
                "risk_allowed": decision.get("risk_allowed"),
                "final_action": decision.get("final_action"),
                "reason": decision.get("reason"),
                "flow_score": decision.get("flow_score"),
                "ict_mss": decision.get("ict_mss"),
                "lifecycle_state": decision.get("lifecycle_state"),
                "entry": decision.get("entry"),
                "stop": decision.get("stop"),
                "target": decision.get("target"),
                "leverage": decision.get("leverage"),
            }

            entries.append(entry)
            entries = entries[-MAX_DECISIONS:]

            atomic_write(str(DECISION_FILE), entries)
