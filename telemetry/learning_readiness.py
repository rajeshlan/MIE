# telemetry/learning_readiness.py

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import json


@dataclass
class LearningReadiness:
    allowed: bool
    score: float
    reason: str
    trade_count: int
    win_rate: float | None


class LearningReadinessEvaluator:
    """
    PHASE-144
    Determines whether system is READY to learn.
    NO learning happens here.

    SAFETY GUARANTEES:
    - Does NOT receive trust_store
    - Does NOT mutate trust
    - Operates only on closed trade telemetry
    """

    def __init__(
        self,
        min_trades: int = 10,
        min_win_rate: float = 0.45,
        path: Path = Path("telemetry/learning_readiness.json"),
    ):
        self.min_trades = min_trades
        self.min_win_rate = min_win_rate
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def evaluate(self, closed_trades: list[dict]):
        trade_count = len(closed_trades)

        if trade_count < self.min_trades:
            return self._emit(
                allowed=False,
                reason="Insufficient trade history",
                trade_count=trade_count,
                win_rate=None,
            )

        wins = [t for t in closed_trades if (t.get("pnl") or 0) > 0]
        win_rate = round(len(wins) / trade_count, 3)

        if win_rate < self.min_win_rate:
            return self._emit(
                allowed=False,
                reason="Win rate too low",
                trade_count=trade_count,
                win_rate=win_rate,
            )

        return self._emit(
            allowed=True,
            reason="Learning allowed",
            trade_count=trade_count,
            win_rate=win_rate,
        )

    # ==================================================
    # TELEMETRY EMITTER (HARDENED)
    # ==================================================
    def _emit(
        self,
        *,
        allowed: bool,
        reason: str,
        trade_count: int,
        win_rate: float | None,
    ):
        payload = {
            "timestamp": datetime.utcnow().isoformat(),
            "allowed": allowed,
            "reason": reason,
            "trade_count": trade_count,
            "win_rate": win_rate,
        }

        if self.path.exists():
            try:
                data = json.loads(self.path.read_text())

                # 🔒 HARD GUARD — auto-heal legacy dict
                if not isinstance(data, list):
                    data = []

            except Exception:
                data = []
        else:
            data = []

        data.append(payload)
        self.path.write_text(json.dumps(data, indent=2))

        print(
            f"🧬 Learning Readiness | allowed={allowed} | "
            f"{'score=' + str(win_rate) if win_rate is not None else ''} | "
            f"reason={reason}"
        )

        return payload
