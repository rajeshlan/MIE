# telemetry/confidence_delta_engine.py

from collections import defaultdict
from pathlib import Path
import json
from statistics import mean


class ConfidenceDeltaEngine:
    """
    PHASE-139
    Computes relative performance deltas between confidence buckets.
    Read-only analytics.
    """

    def __init__(
        self,
        source: Path = Path("telemetry/confidence_performance.json"),
        target: Path = Path("telemetry/confidence_deltas.json"),
        min_samples: int = 5,
    ):
        self.source = source
        self.target = target
        self.min_samples = min_samples

    def run(self):
        if not self.source.exists():
            return  # nothing to analyze yet

        data = json.loads(self.source.read_text())

        buckets = defaultdict(list)
        for row in data:
            buckets[row["confidence"]].append(row["pnl"])

        # Compute global baseline
        all_pnls = [row["pnl"] for row in data]
        if not all_pnls:
            return

        baseline = mean(all_pnls)

        deltas = []

        for confidence, pnls in buckets.items():
            if len(pnls) < self.min_samples:
                continue

            avg_pnl = mean(pnls)
            delta = round(avg_pnl - baseline, 4)

            deltas.append({
                "confidence": confidence,
                "samples": len(pnls),
                "avg_pnl": round(avg_pnl, 4),
                "delta_vs_baseline": delta,
            })

        self.target.parent.mkdir(parents=True, exist_ok=True)
        self.target.write_text(json.dumps(sorted(deltas, key=lambda x: x["confidence"]), indent=2))
