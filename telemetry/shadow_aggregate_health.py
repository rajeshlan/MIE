# telemetry/shadow_aggregate_health.py

from pathlib import Path
from datetime import datetime
import json
import statistics


class ShadowAggregateHealth:
    """
    PHASE-156
    Aggregates shadow learning dry-run deltas (READ-ONLY).
    NO trust mutation.
    NO learning.
    """

    MIN_SAMPLES = 20
    MIN_MEAN_DELTA = 0.02
    MAX_STD_DELTA = 0.15

    def __init__(
        self,
        source: Path = Path("telemetry/shadow_learning_dryrun.json"),
        output: Path = Path("telemetry/shadow_aggregate_health.json"),
    ):
        self.source = source
        self.output = output
        self.output.parent.mkdir(parents=True, exist_ok=True)

    def evaluate(self) -> dict:
        if not self.source.exists():
            return self._emit(
                samples=0,
                deltas=[],
                reason="No shadow learning data",
            )

        try:
            data = json.loads(self.source.read_text())
        except Exception:
            return self._emit(
                samples=0,
                deltas=[],
                reason="Corrupted shadow learning file",
            )

        deltas = []
        for entry in data:
            deltas.extend(entry.get("deltas", []))

        if not deltas:
            return self._emit(
                samples=0,
                deltas=[],
                reason="No deltas recorded",
            )

        mean_delta = statistics.mean(deltas)
        std_delta = statistics.pstdev(deltas) if len(deltas) > 1 else 0.0
        max_delta = max(deltas)

        eligible = (
            len(deltas) >= self.MIN_SAMPLES
            and mean_delta >= self.MIN_MEAN_DELTA
            and std_delta <= self.MAX_STD_DELTA
        )

        reason = "Eligible" if eligible else self._failure_reason(
            len(deltas), mean_delta, std_delta
        )

        payload = {
            "timestamp": datetime.utcnow().isoformat(),
            "samples": len(deltas),
            "mean_delta": round(mean_delta, 6),
            "max_delta": round(max_delta, 6),
            "std_delta": round(std_delta, 6),
            "eligible": eligible,
            "reason": reason,
        }

        self._persist(payload)
        return payload

    def _failure_reason(self, samples, mean, std):
        if samples < self.MIN_SAMPLES:
            return "Insufficient samples"
        if mean < self.MIN_MEAN_DELTA:
            return "Mean delta too small"
        if std > self.MAX_STD_DELTA:
            return "Delta variance too high"
        return "Unknown"

    def _emit(self, *, samples, deltas, reason):
        payload = {
            "timestamp": datetime.utcnow().isoformat(),
            "samples": samples,
            "mean_delta": 0.0,
            "max_delta": max(deltas) if deltas else 0.0,
            "std_delta": 0.0,
            "eligible": False,
            "reason": reason,
        }
        self._persist(payload)
        return payload

    def _persist(self, payload: dict):
        if self.output.exists():
            try:
                history = json.loads(self.output.read_text())
            except Exception:
                history = []
        else:
            history = []

        history.append(payload)
        self.output.write_text(json.dumps(history, indent=2))
