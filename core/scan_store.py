import json
from datetime import datetime
from pathlib import Path

SCAN_FILE = Path("data/scan_results.jsonl")
SCAN_FILE.parent.mkdir(exist_ok=True)

def store_scan_result(result: dict):
    result["timestamp"] = datetime.utcnow().isoformat()
    with open(SCAN_FILE, "a") as f:
        f.write(json.dumps(result) + "\n")

def load_latest_scan():
    if not SCAN_FILE.exists():
        return []

    latest = {}
    with open(SCAN_FILE, "r") as f:
        for line in f:
            row = json.loads(line)
            latest[row["symbol"]] = row

    return list(latest.values())
