from pathlib import Path
import json
from datetime import datetime, timezone


class ConfidenceTrend:
    """
    PHASE-177 — CONFIDENCE TREND (READ-ONLY)

    Computes slope / direction of confidence EMA over time.
    """

    OUTPUT_PATH = Path("telemetry/confidence_trend.json")
    WINDOW = 6  # last N EMA points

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

    @classmethod
    def compute(cls, *, ema_value: float) -> dict:
        history = cls.load_history()
        history.append(float(ema_value))
        history = history[-cls.WINDOW :]

        slope = 0.0
        direction = "FLAT"

        if len(history) >= 2:
            slope = history[-1] - history[0]

            if slope > 0.001:
                direction = "UP"
            elif slope < -0.001:
                direction = "DOWN"

        return {
            "confidence_ema": round(ema_value, 6),
            "slope": round(slope, 6),
            "direction": direction,
            "samples": len(history),
            "history": [round(v, 6) for v in history],
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    @classmethod
    def persist(cls, payload: dict) -> None:
        cls.OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
        with open(cls.OUTPUT_PATH, "w") as f:
            json.dump(payload, f, indent=2)
