# telemetry/trust_rebalance_engine.py

from pathlib import Path
import json


class TrustRebalanceEngine:
    """
    PHASE-140
    Computes hypothetical trust adjustments.
    DOES NOT mutate trust store.
    """

    def __init__(
        self,
        confidence_deltas: Path = Path("telemetry/confidence_deltas.json"),
        trust_store_path: Path = Path("attribution/trust_store.json"),
        output_path: Path = Path("telemetry/trust_rebalance_suggestions.json"),
        alpha: float = 0.15,   # learning rate (soft)
        max_step: float = 0.05,
    ):
        self.confidence_deltas = confidence_deltas
        self.trust_store_path = trust_store_path
        self.output_path = output_path
        self.alpha = alpha
        self.max_step = max_step

    def run(self):
        if not self.confidence_deltas.exists():
            return

        if not self.trust_store_path.exists():
            return

        deltas = json.loads(self.confidence_deltas.read_text())
        trust_store = json.loads(self.trust_store_path.read_text())

        suggestions = []

        for strategy, regimes in trust_store.get("strategies", {}).items():
            for regime, stats in regimes.items():
                base_trust = stats.get("trust")
                if base_trust is None:
                    continue

                # find matching confidence delta
                matching = [
                    d for d in deltas
                    if abs(d["confidence"] - stats.get("confidence", 0)) < 0.05
                ]

                if not matching:
                    continue

                avg_delta = sum(d["delta_vs_baseline"] for d in matching) / len(matching)

                raw_adjustment = avg_delta * self.alpha
                adjustment = max(-self.max_step, min(self.max_step, raw_adjustment))
                suggested = round(max(0.0, min(1.0, base_trust + adjustment)), 4)

                suggestions.append({
                    "strategy": strategy,
                    "regime": regime,
                    "base_trust": base_trust,
                    "suggested_trust": suggested,
                    "delta": round(suggested - base_trust, 4),
                    "confidence_alignment": round(avg_delta, 4),
                })

        self.output_path.parent.mkdir(parents=True, exist_ok=True)
        self.output_path.write_text(json.dumps(suggestions, indent=2))
