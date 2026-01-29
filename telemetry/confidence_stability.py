from pathlib import Path
import json
from datetime import datetime, timezone
import math


class ConfidenceStability:
    """
    PHASE-176 — CONFIDENCE STABILITY (READ-ONLY)

    Computes rolling stability / volatility of confidence EMA.
    """

    OUTPUT_PATH = Path("telemetry/confidence_stability.json")
    WINDOW = 10  # last N EMA points

    @classmethod
    def load_history(cls) -> list[float]:
        if not cls.OUTPUT_PATH.exists():
            return []
        try:
            with open(cls.OUTPUT_PATH, "r") as f:
                payload = json.load(f)
            return payload.get("history", [])
        except Exception:
            return []

    @staticmethod
    def std(values: list[float]) -> float:
        if len(values) < 2:
            return 0.0
        mean = sum(values) / len(values)
        var = sum((v - mean) ** 2 for v in values) / len(values)
        return math.sqrt(var)

    @classmethod
    def compute(cls, *, ema_value: float) -> dict:
        history = cls.load_history()
        history.append(float(ema_value))
        history = history[-cls.WINDOW :]

        volatility = cls.std(history)

        # Stability is inverse of volatility (bounded)
        stability = max(1.0 - volatility, 0.0)

        return {
            "confidence_ema": round(ema_value, 6),
            "stability": round(stability, 6),
            "volatility": round(volatility, 6),
            "samples": len(history),
            "history": [round(v, 6) for v in history],
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    @classmethod
    def persist(cls, payload: dict) -> None:
        cls.OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
        with open(cls.OUTPUT_PATH, "w") as f:
            json.dump(payload, f, indent=2)
