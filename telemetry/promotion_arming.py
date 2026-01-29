from datetime import datetime
from pathlib import Path
import json


class PromotionArming:
    """
    PHASE-165
    Tracks consecutive promotion-safe runs.
    STATEFUL (single object, not append-only).
    """

    REQUIRED_CONSECUTIVE = 3

    def __init__(self, path: Path = Path("telemetry/promotion_arming.json")):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

        # 🔒 ALWAYS load as DICT
        if self.path.exists():
            try:
                data = json.loads(self.path.read_text())
                if not isinstance(data, dict):
                    data = {}
            except Exception:
                data = {}
        else:
            data = {}

        # defaults
        self.state = data
        self.state.setdefault("consecutive", 0)
        self.state.setdefault("armed", False)
        self.state.setdefault("last_updated", None)

    def update(self, *, eligible: bool) -> dict:
        if eligible:
            self.state["consecutive"] += 1
        else:
            self.state["consecutive"] = 0

        self.state["armed"] = (
            self.state["consecutive"] >= self.REQUIRED_CONSECUTIVE
        )

        self.state["last_updated"] = datetime.utcnow().isoformat()
        self._save()
        return self.state

    def snapshot(self) -> dict:
        return dict(self.state)

    def _save(self):
        self.path.write_text(json.dumps(self.state, indent=2))
