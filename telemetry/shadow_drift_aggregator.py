from collections import defaultdict
from statistics import mean, pstdev
from datetime import datetime
import json
from pathlib import Path


class ShadowDriftAggregator:
    """
    PHASE-147
    Aggregates shadow learning deltas over time (read-only).
    """

    def __init__(self, path: Path = Path("telemetry/shadow_drift_summary.json")):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.buffer = defaultdict(list)

    def observe(self, *, strategy: str, regime: str, confidence_delta: float, expectancy_delta: float):
        key = (strategy, regime)
        self.buffer[key].append({
            "confidence": confidence_delta,
            "expectancy": expectancy_delta,
        })

    def flush(self):
        records = []

        for (strategy, regime), samples in self.buffer.items():
            confs = [s["confidence"] for s in samples]
            exps = [s["expectancy"] for s in samples]

            record = {
                "timestamp": datetime.utcnow().isoformat(),
                "strategy": strategy,
                "regime": regime,
                "samples": len(samples),
                "avg_confidence_delta": round(mean(confs), 4),
                "avg_expectancy_delta": round(mean(exps), 4),
                "volatility": round(pstdev(confs) if len(confs) > 1 else 0.0, 4),
                "drift_direction": (
                    "POSITIVE" if mean(confs) > 0 else
                    "NEGATIVE" if mean(confs) < 0 else
                    "FLAT"
                ),
            }

            records.append(record)

        if not records:
            return

        if self.path.exists():
            try:
                history = json.loads(self.path.read_text())
            except Exception:
                history = []
        else:
            history = []

        history.extend(records)
        self.path.write_text(json.dumps(history, indent=2))
        self.buffer.clear()
