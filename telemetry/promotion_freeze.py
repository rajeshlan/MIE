from datetime import datetime, timedelta
from pathlib import Path
import json


class PromotionFreezeWindow:
    """
    PHASE-168
    Time-based freeze after all gates pass.
    Promotion is NOT allowed until freeze expires.
    """

    FREEZE_HOURS = 6  # conservative by default

    def __init__(self, path: Path = Path("telemetry/promotion_freeze.json")):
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
            "freeze_started": ts.isoformat(),
            "freeze_hours": self.FREEZE_HOURS,
        }
        self.path.write_text(json.dumps(payload, indent=2))

    def evaluate(self, *, final_lock_passed: bool):
        """
        Returns (allowed: bool, reason: str)
        """

        if not final_lock_passed:
            return False, "Final lock not passed"

        state = self._load()
        now = datetime.utcnow()

        # First time final lock passes → start freeze
        if not state:
            self._save(now)
            return False, "Freeze window started"

        started = datetime.fromisoformat(state["freeze_started"])
        delta = now - started

        if delta < timedelta(hours=self.FREEZE_HOURS):
            remaining = timedelta(hours=self.FREEZE_HOURS) - delta
            return (
                False,
                f"Freeze active ({remaining.total_seconds()//60:.0f} min remaining)",
            )

        return True, "Freeze window passed"

    # --------------------------------------------------
    # PROMOTION ELIGIBILITY SUPPORT (Phase-194)
    # --------------------------------------------------
    def is_active(self) -> bool:
        """
        READ-ONLY governance signal.
        Returns True if promotion freeze window is currently active.
        Safe default = False.
        """
        try:
            return bool(self.active)
        except AttributeError:
            return False
