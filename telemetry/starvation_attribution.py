from collections import Counter
from datetime import datetime
from pathlib import Path
import json


class StarvationAttribution:
    """
    PHASE-133 — Explains WHY starvation occurred.
    Attributes starvation to regimes & strategies.
    Append-only, audit-safe.
    """

    def __init__(self, path: Path = Path("telemetry/starvation_attribution.json")):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def record(
        self,
        *,
        regimes: list,
        strategies: list,
        detected: int,
        approved: int,
        symbols_scanned: int,
        reason: str = "NO_APPROVED_SIGNALS",
    ):
        payload = {
            "timestamp": datetime.utcnow().isoformat(),
            "symbols_scanned": symbols_scanned,
            "detected": detected,
            "approved": approved,
            "regimes": dict(Counter(str(regime) for regime in regimes)),
            "strategies": dict(Counter(str(strategy) for strategy in strategies)),
            "reason": reason,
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
