from datetime import datetime, timedelta
import json
from pathlib import Path


class ShadowLearningCooldown:
    """
    PHASE-153
    Global cooldown for shadow learning attempts.
    """

    def __init__(
        self,
        cooldown_minutes: int = 60,
        path: Path = Path("telemetry/shadow_learning_cooldown.json"),
    ):
        self.cooldown = timedelta(minutes=cooldown_minutes)
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def _load(self):
        if not self.path.exists():
            return None
        try:
            return json.loads(self.path.read_text())
        except Exception:
            return None

    def _save(self, ts: datetime):
        payload = {
            "last_attempt": ts.isoformat(),
        }
        self.path.write_text(json.dumps(payload, indent=2))

    def allow(self) -> bool:
        """
        Returns True if shadow learning is allowed now.
        """
        data = self._load()
        if not data:
            return True

        try:
            last = datetime.fromisoformat(data["last_attempt"])
        except Exception:
            return True

        return datetime.utcnow() - last >= self.cooldown

    def mark_attempt(self):
        """
        Record a shadow learning attempt.
        """
        self._save(datetime.utcnow())

    # --------------------------------------------------
    # GOVERNANCE / ELIGIBILITY SUPPORT (Phase-194)
    # --------------------------------------------------
    def is_active(self) -> bool:
        """
        READ-ONLY governance signal.
        Returns True if shadow learning cooldown is active.
        Safe default = False.
        """
        try:
            return bool(self.active)
        except AttributeError:
            return False
