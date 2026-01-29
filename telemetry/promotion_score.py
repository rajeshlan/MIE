from pathlib import Path
import json
from datetime import datetime, timezone


class PromotionScore:
    """
    PHASE-180 — PROMOTION SCORE (READ-ONLY, LOCKED)

    Converts confidence health into a promotion readiness score.
    DOES NOT unlock promotion.
    """

    OUTPUT_PATH = Path("telemetry/promotion_score.json")

    @staticmethod
    def compute(*, confidence_health_payload: dict) -> dict:
        health = float(confidence_health_payload.get("confidence_health", 0.0))

        # Hard clamp (defensive)
        score = max(min(health, 1.0), 0.0)

        return {
            "promotion_score": round(score, 6),
            "confidence_health": round(health, 6),
            "interpretation": PromotionScore.interpret(score),
            "locked": True,  # 🔒 explicit lock
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    @staticmethod
    def interpret(score: float) -> str:
        if score < 0.4:
            return "NOT_READY"
        if score < 0.6:
            return "EARLY"
        if score < 0.8:
            return "PROMISING"
        return "STRONG"

    @classmethod
    def persist(cls, payload: dict) -> None:
        cls.OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
        with open(cls.OUTPUT_PATH, "w") as f:
            json.dump(payload, f, indent=2)
