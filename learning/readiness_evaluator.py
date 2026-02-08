from dataclasses import dataclass

@dataclass
class LearningReadiness:
    ready: bool
    reason: str
    metrics: dict


def evaluate_learning_readiness(telemetry: dict, safety: dict) -> LearningReadiness:
    samples = len(telemetry.get("confidence", []))
    regimes = telemetry.get("regimes", {})
    pauses = safety.get("pauses", 0)
    daily_loss = safety.get("daily_loss_hit", 0)

    if samples < 50:
        return LearningReadiness(
            ready=False,
            reason="Insufficient confidence samples",
            metrics={"samples": samples}
        )

    if pauses > 0 or daily_loss > 0:
        return LearningReadiness(
            ready=False,
            reason="Safety events detected",
            metrics={"pauses": pauses, "daily_loss": daily_loss}
        )

    if len(regimes) < 1:
        return LearningReadiness(
            ready=False,
            reason="No stable regime detected",
            metrics={"regimes": regimes}
        )

    return LearningReadiness(
        ready=True,
        reason="All learning conditions satisfied",
        metrics={
            "samples": samples,
            "regimes": regimes,
            "safety_clear": True
        }
    )
