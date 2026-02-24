import json
from pathlib import Path

DECISION_FILE = Path("telemetry/decision_log.json")


def load_decision_log():
    if not DECISION_FILE.exists():
        return []

    try:
        return json.loads(DECISION_FILE.read_text())
    except Exception:
        return []
