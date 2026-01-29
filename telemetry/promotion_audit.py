# telemetry/promotion_audit.py

from datetime import datetime
from pathlib import Path
import json


class PromotionAudit:
    """
    PHASE-161
    Append-only audit log for promotion visibility.

    🔒 READ-ONLY
    ❌ NO decisions
    ❌ NO mutations
    ❌ NO promotion
    """

    def __init__(self, path: Path = Path("telemetry/promotion_audit.json")):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def record(
        self,
        *,
        eligible: bool,
        reason: str,
        closed_trades: int,
        shadow_samples: int,
        in_recovery: bool,
        in_cooldown: bool,
        starvation: bool,
        snapshot: dict,
    ):
        """
        Records ONE promotion evaluation snapshot.
        """

        payload = {
            "timestamp": datetime.utcnow().isoformat(),
            "eligible": eligible,
            "reason": reason,

            # Structured signals (machine-readable)
            "closed_trades": closed_trades,
            "shadow_samples": shadow_samples,
            "in_recovery": in_recovery,
            "in_cooldown": in_cooldown,
            "starvation": starvation,

            # Full system snapshot (human + future-proof)
            "snapshot": snapshot,
        }

        if self.path.exists():
            try:
                data = json.loads(self.path.read_text())
            except Exception:
                data = []
        else:
            data = []

        data.append(payload)
        self.path.write_text(json.dumps(data, indent=2))
