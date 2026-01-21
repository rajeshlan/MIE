# attribution/strategy_outcome_store.py

import json
from pathlib import Path
from datetime import datetime

LOG_DIR = Path("logs")
LOG_DIR.mkdir(exist_ok=True)

FILE = LOG_DIR / "strategy_outcomes.jsonl"


class StrategyOutcomeStore:
    """
    Single source of truth for resolved strategy outcomes.
    Phase-30 foundation.
    """

    def __init__(self, file_path: Path = FILE):
        self.file_path = file_path

    def record(
        self,
        *,
        symbol: str,
        strategy: str,
        regime: str,
        verdict: str,
        confidence: float | None,
        grade: str | None,
        pnl_pct: float,
        bars_held: int | None = None,
        ts: str | None = None,
    ):
        record = {
            "ts": ts or datetime.utcnow().isoformat(),
            "symbol": symbol,
            "strategy": strategy or "UNKNOWN",
            "regime": regime,
            "verdict": verdict,
            "confidence": confidence,
            "grade": grade,
            "pnl_pct": pnl_pct,
            "bars_held": bars_held,
        }

        with open(self.file_path, "a") as f:
            f.write(json.dumps(record) + "\n")
