# execution/paper_ledger.py

import json
from pathlib import Path

LEDGER_PATH = Path("data/paper_fills.json")
LEDGER_PATH.parent.mkdir(exist_ok=True)


def log_paper_fill(fill: dict):
    if not fill:
        return

    records = []
    if LEDGER_PATH.exists():
        records = json.loads(LEDGER_PATH.read_text())

    records.append(fill)
    LEDGER_PATH.write_text(json.dumps(records, indent=2))
