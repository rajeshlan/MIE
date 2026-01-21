# risk/gate.py

from dataclasses import dataclass

@dataclass
class RiskGateResult:
    allowed: bool
    reason: str


def evaluate_risk(risk_engine, decision: dict) -> RiskGateResult:
    """
    Read-only risk evaluation.
    Does NOT mutate state or execute trades.
    """

    if risk_engine is None:
        return RiskGateResult(True, "RISK_OK")

    if getattr(risk_engine, "paused", False):
        return RiskGateResult(False, "RISK_PAUSED")

    if getattr(risk_engine, "daily_loss_hit", False):
        return RiskGateResult(False, "RISK_DAILY_LOSS_LIMIT")

    if getattr(risk_engine, "consecutive_loss_hit", False):
        return RiskGateResult(False, "RISK_CONSECUTIVE_LOSS_LIMIT")

    return RiskGateResult(True, "RISK_OK")
