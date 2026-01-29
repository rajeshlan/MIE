from pathlib import Path
import json
from datetime import datetime, timezone


class ConfidenceEngine:
    """
    PHASE-171 — CONFIDENCE ENGINE (READ-ONLY)

    Purpose:
    - Convert shadow deltas into a bounded confidence score
    - Persist confidence telemetry
    - NEVER mutate trust
    """

    OUTPUT_PATH = Path("telemetry/confidence_scores.json")

    @staticmethod
    def compute(*, shadow_deltas: list[dict]) -> dict:
        """
        shadow_deltas: list of simulated deltas from shadow learning
        Returns confidence summary dict
        """

        if not shadow_deltas:
            return {
                "confidence": 0.0,
                "samples": 0,
                "mean_delta": 0.0,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }

        deltas = [d.get("delta", 0.0) for d in shadow_deltas]

        mean_delta = sum(deltas) / len(deltas)

        # Bounded confidence: sigmoid-like clamp
        confidence = max(min(mean_delta, 1.0), -1.0)

        return {
            "confidence": round(confidence, 6),
            "samples": len(deltas),
            "mean_delta": round(mean_delta, 6),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    @classmethod
    def persist(cls, summary: dict) -> None:
        cls.OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
        with open(cls.OUTPUT_PATH, "w") as f:
            json.dump(summary, f, indent=2)
