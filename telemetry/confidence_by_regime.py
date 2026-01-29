from pathlib import Path
import json
from datetime import datetime, timezone


class ConfidenceByRegime:
    """
    PHASE-173 — CONFIDENCE BY REGIME (READ-ONLY)

    Aggregates shadow deltas by market regime.
    """

    OUTPUT_PATH = Path("telemetry/confidence_by_regime.json")

    @staticmethod
    def compute(*, shadow_deltas: list[dict]) -> dict:
        """
        Each delta item is expected to optionally include:
        - regime (str)
        - delta (float)
        """
        buckets: dict[str, list[float]] = {}

        for d in shadow_deltas or []:
            regime = d.get("regime", "UNKNOWN")
            delta = float(d.get("delta", 0.0))
            buckets.setdefault(regime, []).append(delta)

        summary = {}
        for regime, deltas in buckets.items():
            if not deltas:
                continue
            mean_delta = sum(deltas) / len(deltas)
            summary[regime] = {
                "confidence": round(max(min(mean_delta, 1.0), -1.0), 6),
                "samples": len(deltas),
                "mean_delta": round(mean_delta, 6),
            }

        return {
            "by_regime": summary,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    @classmethod
    def persist(cls, payload: dict) -> None:
        cls.OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
        with open(cls.OUTPUT_PATH, "w") as f:
            json.dump(payload, f, indent=2)
