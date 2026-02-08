import json
from pathlib import Path

SCAN_FILE = Path("telemetry/scan_snapshot.json")

def load_scan_snapshot():
    if not SCAN_FILE.exists():
        return None

    try:
        return json.loads(SCAN_FILE.read_text())
    except Exception:
        return None
