#performance/ledger_writer.py

import json
from pathlib import Path
from performance.ledger_schema import PerformanceRecord


LEDGER_DIR = Path("performance")
LEDGER_DIR.mkdir(exist_ok=True)
LEDGER_FILE = LEDGER_DIR / "strategy_ledger.jsonl"


def write_performance(record: PerformanceRecord):
    with LEDGER_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record.__dict__, default=str) + "\n")
