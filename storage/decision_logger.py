import json
from pathlib import Path


def log_decision(decision: dict, mode: str):
    assert isinstance(decision, dict), "Decision must be normalized dict"

    path = Path("logs")
    path.mkdir(exist_ok=True)

    file = path / f"decisions.{mode.lower()}.jsonl"

    with file.open("a", encoding="utf-8") as f:
        f.write(json.dumps(decision, default=str) + "\n")
