from dataclasses import dataclass
from datetime import datetime


@dataclass
class LearningReadiness:
    allowed: bool
    reason: str
    checked_at: str


class LearningReadinessGate:
    """
    PHASE-142
    Determines whether the system is allowed to learn.
    """

    MIN_TRADES = 30

    @staticmethod
    def evaluate(*, trade_count: int, starvation: bool, mode: str) -> LearningReadiness:
        if mode == "REPLAY":
            return LearningReadiness(
                allowed=False,
                reason="Replay mode — learning disabled",
                checked_at=datetime.utcnow().isoformat(),
            )

        if starvation:
            return LearningReadiness(
                allowed=False,
                reason="Market starvation active",
                checked_at=datetime.utcnow().isoformat(),
            )

        if trade_count < LearningReadinessGate.MIN_TRADES:
            return LearningReadiness(
                allowed=False,
                reason=f"Insufficient trades ({trade_count}/{LearningReadinessGate.MIN_TRADES})",
                checked_at=datetime.utcnow().isoformat(),
            )

        return LearningReadiness(
            allowed=True,
            reason="Learning permitted",
            checked_at=datetime.utcnow().isoformat(),
        )
