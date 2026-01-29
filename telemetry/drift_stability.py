from statistics import mean
from datetime import datetime
import json
from pathlib import Path


class DriftStabilityScorer:
    """
    PHASE-148
    Scores stability of shadow drift (read-only).
    """

    def __init__(self, source: Path, out: Path = Path("telemetry/drift_stability.json")):
        self.source = source
        self.out = out
        self.out.parent.mkdir(parents=True, exist_ok=True)

    def run(self):
        if not self.source.exists():
            return

        try:
            data = json.loads(self.source.read_text())
        except Exception:
            return

        results = []

        for entry in data:
            mean_delta = entry.get("avg_confidence_delta", 0.0)
            volatility = entry.get("volatility", 0.0)
            samples = entry.get("samples", 0)

            if samples < 3:
                continue  # too little data

            stability = abs(mean_delta) / (volatility + 1e-6)
            stability = round(min(stability, 1.0), 3)

            if stability >= 0.75:
                label = "STABLE"
            elif stability >= 0.40:
                label = "NOISY"
            else:
                label = "CHAOTIC"

            results.append({
                "timestamp": datetime.utcnow().isoformat(),
                "strategy": entry["strategy"],
                "regime": entry["regime"],
                "samples": samples,
                "stability_score": stability,
                "volatility": volatility,
                "mean_delta": mean_delta,
                "classification": label,
            })

        if not results:
            return

        self.out.write_text(json.dumps(results, indent=2))
