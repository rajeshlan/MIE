from pathlib import Path
import json
from datetime import datetime, timezone


class ConfidenceHealth:
    """
    PHASE-178 — CONFIDENCE HEALTH SCORE (READ-ONLY)

    Combines EMA, stability, and trend into a single health score.
    """

    OUTPUT_PATH = Path("telemetry/confidence_health.json")

    # Fixed interpretation weights (non-learned)
    WEIGHTS = {
        "ema": 0.4,
        "stability": 0.4,
        "trend": 0.2,
    }

    TREND_SCORE = {
        "UP": 1.0,
        "FLAT": 0.5,
        "DOWN": 0.0,
    }

    @classmethod
    def compute(
        cls,
        *,
        ema_payload: dict,
        stability_payload: dict,
        trend_payload: dict,
    ) -> dict:
        ema = float(ema_payload.get("confidence_ema", 0.0))
        stability = float(stability_payload.get("stability", 0.0))
        direction = trend_payload.get("direction", "FLAT")

        # Normalize EMA from [-1, 1] → [0, 1]
        ema_norm = (ema + 1.0) / 2.0
        ema_norm = max(min(ema_norm, 1.0), 0.0)

        trend_score = cls.TREND_SCORE.get(direction, 0.5)

        health = (
            cls.WEIGHTS["ema"] * ema_norm
            + cls.WEIGHTS["stability"] * stability
            + cls.WEIGHTS["trend"] * trend_score
        )

        return {
            "confidence_health": round(health, 6),
            "components": {
                "ema_normalized": round(ema_norm, 6),
                "stability": round(stability, 6),
                "trend_direction": direction,
                "trend_score": trend_score,
            },
            "weights": cls.WEIGHTS,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    @classmethod
    def persist(cls, payload: dict) -> None:
        cls.OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
        with open(cls.OUTPUT_PATH, "w") as f:
            json.dump(payload, f, indent=2)
