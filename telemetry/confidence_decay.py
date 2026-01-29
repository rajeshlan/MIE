from datetime import datetime, timezone
from pathlib import Path
import json


class ConfidenceDecay:
    """
    PHASE-172 — CONFIDENCE DECAY (READ-ONLY)

    Applies time-based decay to confidence telemetry.
    """

    DECAY_PER_HOUR = 0.01  # 1% per hour
    FLOOR = 0.0

    @staticmethod
    def apply(*, current: dict, previous: dict | None) -> dict:
        if not previous:
            return current

        prev_ts = previous.get("timestamp")
        if not prev_ts:
            return current

        try:
            t_prev = datetime.fromisoformat(prev_ts)
        except Exception:
            return current

        now = datetime.now(timezone.utc)
        elapsed_hours = max(
            (now - t_prev).total_seconds() / 3600.0,
            0.0,
        )

        decay = elapsed_hours * ConfidenceDecay.DECAY_PER_HOUR

        decayed_conf = max(
            current["confidence"] - decay,
            ConfidenceDecay.FLOOR,
        )

        return {
            **current,
            "confidence": round(decayed_conf, 6),
            "decay_applied": round(decay, 6),
        }

    @staticmethod
    def load_previous(path: Path) -> dict | None:
        if not path.exists():
            return None
        try:
            with open(path, "r") as f:
                return json.load(f)
        except Exception:
            return None
