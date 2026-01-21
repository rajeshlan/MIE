# execution/paper_exit_ledger.py

import json
from pathlib import Path

PATH = Path("data/paper_exits.json")
PATH.parent.mkdir(exist_ok=True)


def log_paper_exit(exit_trade: dict):
    if not exit_trade:
        return

    data = []
    if PATH.exists():
        data = json.loads(PATH.read_text())

    data.append(exit_trade)
    PATH.write_text(json.dumps(data, indent=2))
