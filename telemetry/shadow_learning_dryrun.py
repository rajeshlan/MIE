from dataclasses import dataclass
import json
from pathlib import Path

from telemetry.shadow_learning_schema import ShadowLearningRecord


@dataclass
class ShadowLearningDelta:
    strategy: str
    regime: str
    current_trust: float
    proposed_trust: float
    delta: float


class ShadowLearningDryRun:
    """
    PHASE-151
    Simulates learning effects without mutating trust.
    """

    def __init__(
        self,
        trust_store,
        path: Path = Path("telemetry/shadow_learning_dryrun.json"),
    ):
        # --------------------------------------------------
        # PHASE-155 — READ-ONLY TRUST SNAPSHOT (MANDATORY)
        # --------------------------------------------------
        self.trust_snapshot = trust_store.snapshot()

        assert isinstance(
            self.trust_snapshot, dict
        ), "Shadow learning must receive snapshot only"

        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def simulate(self, *, max_delta: float, scope: str):
        """
        Records shadow learning contract intent only.
        No deltas are written in this phase.
        """

        record = ShadowLearningRecord.build(
            phase="SHADOW_DRYRUN",
            mode=None,
            allowed=True,
            scope=scope,
            max_delta=max_delta,
            reason="Shadow dry-run only",
        )

        self._append(record.serialize())

    def latest(self) -> dict:
        """
        Returns the most recent dry-run snapshot.
        Safe read-only helper for Phase-152+.
        """
        if not self.path.exists():
            return {}

        try:
            data = json.loads(self.path.read_text())
        except Exception:
            return {}

        if not data:
            return {}

        return data[-1]

    def _append(self, payload: dict):
        if self.path.exists():
            try:
                data = json.loads(self.path.read_text())
            except Exception:
                data = []
        else:
            data = []

        data.append(payload)
        self.path.write_text(json.dumps(data, indent=2))
