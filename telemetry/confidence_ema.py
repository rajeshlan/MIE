from pathlib import Path
import json
from datetime import datetime, timezone


class ConfidenceEMA:
    """
    PHASE-175 — CONFIDENCE EMA SMOOTHING (READ-ONLY)

    Applies EMA smoothing to weighted confidence.
    """

    OUTPUT_PATH = Path("telemetry/confidence_ema.json")
    ALPHA = 0.2  # smoothing factor (slow & stable)

    @classmethod
    def compute(cls, *, current_weighted: dict, previous_ema: dict | None) -> dict:
        current_conf = float(current_weighted.get("confidence_weighted", 0.0))

        if not previous_ema:
            ema = current_conf
        else:
            prev = float(previous_ema.get("confidence_ema", 0.0))
            ema = cls.ALPHA * current_conf + (1 - cls.ALPHA) * prev

        return {
            "confidence_ema": round(ema, 6),
            "raw_confidence": round(current_conf, 6),
            "alpha": cls.ALPHA,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    @classmethod
    def load_previous(cls) -> dict | None:
        if not cls.OUTPUT_PATH.exists():
            return None
        try:
            with open(cls.OUTPUT_PATH, "r") as f:
                return json.load(f)
        except Exception:
            return None

    @classmethod
    def persist(cls, payload: dict) -> None:
        cls.OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
        with open(cls.OUTPUT_PATH, "w") as f:
            json.dump(payload, f, indent=2)
