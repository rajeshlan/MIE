from pathlib import Path
import json
from datetime import datetime, timezone


class ConfidenceWeighted:
    """
    PHASE-174 — REGIME-WEIGHTED CONFIDENCE (READ-ONLY)

    Combines per-regime confidence into a single weighted score.
    """

    OUTPUT_PATH = Path("telemetry/confidence_weighted.json")

    # Deterministic regime weights (institutional bias)
    REGIME_WEIGHTS = {
        "TRENDING": 1.0,
        "RANGING": 0.6,
        "DEAD": 0.2,
    }

    @classmethod
    def compute(cls, *, by_regime_payload: dict) -> dict:
        by_regime = by_regime_payload.get("by_regime", {}) if by_regime_payload else {}

        weighted_sum = 0.0
        weight_total = 0.0
        breakdown = {}

        for regime, stats in by_regime.items():
            conf = float(stats.get("confidence", 0.0))
            samples = int(stats.get("samples", 0))
            weight = cls.REGIME_WEIGHTS.get(regime, 0.0)

            if samples <= 0 or weight <= 0:
                continue

            contrib = conf * weight
            weighted_sum += contrib
            weight_total += weight

            breakdown[regime] = {
                "confidence": conf,
                "weight": weight,
                "contribution": round(contrib, 6),
                "samples": samples,
            }

        final_conf = weighted_sum / weight_total if weight_total > 0 else 0.0

        return {
            "confidence_weighted": round(final_conf, 6),
            "weight_total": round(weight_total, 6),
            "breakdown": breakdown,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    @classmethod
    def persist(cls, payload: dict) -> None:
        cls.OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
        with open(cls.OUTPUT_PATH, "w") as f:
            json.dump(payload, f, indent=2)
