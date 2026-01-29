from datetime import datetime, timedelta
from pathlib import Path
import json


class StrategyRevivalController:
    """
    PHASE-134
    Adaptive strategy revival during prolonged starvation.
    """

    def __init__(
        self,
        *,
        threshold_scans: int = 3,
        revival_window_minutes: int = 30,
        path: Path = Path("storage/state/strategy_revival.json"),
    ):
        self.threshold_scans = threshold_scans
        self.revival_window = timedelta(minutes=revival_window_minutes)
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

        self.state = self._load()

    # --------------------------------------------------
    # STATE
    # --------------------------------------------------
    def _load(self):
        if self.path.exists():
            try:
                return json.loads(self.path.read_text())
            except Exception:
                pass
        return {
            "starvation_count": 0,
            "revival_active": False,
            "activated_at": None,
        }

    def _save(self):
        self.path.write_text(json.dumps(self.state, indent=2))

    # --------------------------------------------------
    # PUBLIC API
    # --------------------------------------------------
    def notify_starvation(self):
        self.state["starvation_count"] += 1

        if (
            not self.state["revival_active"]
            and self.state["starvation_count"] >= self.threshold_scans
        ):
            self.state["revival_active"] = True
            self.state["activated_at"] = datetime.utcnow().isoformat()

        self._save()

    def notify_recovery(self):
        self.state = {
            "starvation_count": 0,
            "revival_active": False,
            "activated_at": None,
        }
        self._save()

    def is_revival_active(self) -> bool:
        if not self.state["revival_active"]:
            return False

        activated_at = datetime.fromisoformat(self.state["activated_at"])
        if datetime.utcnow() - activated_at > self.revival_window:
            self.notify_recovery()
            return False

        return True
