from dataclasses import dataclass, asdict
from datetime import datetime


SCHEMA_VERSION = "1.0.0"


@dataclass
class ShadowLearningRecord:
    """
    PHASE-154
    Versioned shadow learning snapshot.
    """

    schema_version: str
    phase: int
    mode: str
    timestamp: str
    allowed: bool
    scope: str
    max_delta: float
    reason: str | None

    @classmethod
    def build(
        cls,
        *,
        phase: int,
        mode: str,
        allowed: bool,
        scope: str,
        max_delta: float,
        reason: str | None,
    ):
        return cls(
            schema_version=SCHEMA_VERSION,
            phase=phase,
            mode=mode,
            timestamp=datetime.utcnow().isoformat(),
            allowed=allowed,
            scope=scope,
            max_delta=max_delta,
            reason=reason,
        )

    def serialize(self) -> dict:
        return asdict(self)
