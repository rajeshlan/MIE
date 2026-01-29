# telemetry/confidence_pnl_attribution.py

from datetime import datetime
from pathlib import Path
import json


class ConfidencePnLAttribution:
    """
    PHASE-137
    Links confidence, revival, regime, and strategy to realized PnL.
    """

    def __init__(self, path: Path = Path("telemetry/confidence_pnl.json")):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def record(
        self,
        *,
        symbol: str,
        strategy: str,
        regime: str,
        confidence: float,
        revived: bool,
        pnl: float,
        exit_reason: str,
    ):
        payload = {
            "timestamp": datetime.utcnow().isoformat(),
            "symbol": symbol,
            "strategy": strategy,
            "regime": regime,
            "confidence": round(confidence, 4),
            "revived": revived,
            "pnl": round(pnl, 4),
            "exit_reason": exit_reason,
        }

        if self.path.exists():
            try:
                data = json.loads(self.path.read_text())
            except Exception:
                data = []
        else:
            data = []

        data.append(payload)
        self.path.write_text(json.dumps(data, indent=2))
