from dataclasses import dataclass, field
from core.decision.verdict import Verdict


@dataclass
class DecisionEnvelope:
    context: dict
    signal: dict
    risk: dict
    regime: dict
    setup: dict
    state: dict
    verdict: Verdict
    notes: list = field(default_factory=list)

    def snapshot(self) -> dict:
        return {
            "symbol": self.context.get("symbol"),
            "timeframe": self.context.get("timeframe"),
            "signal": self.signal.get("signal"),
            "approved": self.verdict == Verdict.EXECUTE,
            "verdict": self.verdict,
            "notes": self.notes,
            "setup_grade": self.setup.get("grade"),
            "confidence": self.signal.get("confidence"),
            "risk_note": self.risk.get("risk_note"),
        }
