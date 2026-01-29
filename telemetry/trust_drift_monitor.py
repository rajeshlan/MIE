# telemetry/trust_drift_monitor.py

from pathlib import Path
import json
from datetime import datetime
from collections import defaultdict


class TrustDriftMonitor:
    """
    PHASE-141
    Detects unstable trust drift patterns.
    ALERT-ONLY.
    """

    def __init__(
        self,
        suggestions_path: Path = Path("telemetry/trust_rebalance_suggestions.json"),
        alert_path: Path = Path("telemetry/trust_drift_alerts.json"),
        max_step: float = 0.08,
        cumulative_limit: float = 0.15,
    ):
        self.suggestions_path = suggestions_path
        self.alert_path = alert_path
        self.max_step = max_step
        self.cumulative_limit = cumulative_limit

    def run(self):
        if not self.suggestions_path.exists():
            return

        suggestions = json.loads(self.suggestions_path.read_text())
        if not suggestions:
            return

        history = self._load_alert_history()

        grouped = defaultdict(list)
        for s in suggestions:
            key = f"{s['strategy']}::{s['regime']}"
            grouped[key].append(s)

        alerts = []

        for key, items in grouped.items():
            deltas = [i["delta"] for i in items]

            # 1️⃣ Single-step instability
            for d in deltas:
                if abs(d) > self.max_step:
                    alerts.append(self._alert(
                        key,
                        "EXCESSIVE_STEP",
                        d,
                        f"Single trust delta {d:.3f} exceeds limit"
                    ))

            # 2️⃣ Direction oscillation
            if len(deltas) >= 2:
                if deltas[-1] * deltas[-2] < 0:
                    alerts.append(self._alert(
                        key,
                        "OSCILLATION",
                        deltas[-1],
                        "Trust direction flipped"
                    ))

            # 3️⃣ Cumulative drift
            cumulative = sum(deltas)
            if abs(cumulative) > self.cumulative_limit:
                alerts.append(self._alert(
                    key,
                    "CUMULATIVE_DRIFT",
                    cumulative,
                    f"Cumulative drift {cumulative:.3f} exceeds limit"
                ))

        if alerts:
            self._persist(alerts)

    def _alert(self, key, kind, value, reason):
        strategy, regime = key.split("::")
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "strategy": strategy,
            "regime": regime,
            "type": kind,
            "value": round(value, 4),
            "reason": reason,
        }

    def _load_alert_history(self):
        if not self.alert_path.exists():
            return []
        try:
            return json.loads(self.alert_path.read_text())
        except Exception:
            return []

    def _persist(self, alerts):
        data = self._load_alert_history()
        data.extend(alerts)
        self.alert_path.parent.mkdir(parents=True, exist_ok=True)
        self.alert_path.write_text(json.dumps(data, indent=2))
