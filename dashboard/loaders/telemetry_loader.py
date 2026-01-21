import json
from pathlib import Path

FILE = Path("logs/signal_distribution.jsonl")

def load_telemetry():
    if not FILE.exists():
        return {}

    telemetry = {}
    with FILE.open() as f:
        for line in f:
            r = json.loads(line)
            for k, v in r.items():
                telemetry[k] = v

    return telemetry
