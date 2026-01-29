# replay/replay_report.py

from datetime import datetime


class ReplayReport:
    """
    PHASE-132 — Human-readable replay report
    Aggregates analyzer + portfolio summaries.
    """

    def __init__(self, *, analyzer_summary: dict, portfolio_summary: dict):
        self.analyzer = analyzer_summary
        self.portfolio = portfolio_summary
        self.generated_at = datetime.utcnow().isoformat()

    def build(self) -> dict:
        return {
            "meta": {
                "generated_at": self.generated_at,
                "engine": "Market Intelligence Engine",
                "mode": "REPLAY",
            },
            "portfolio": self.portfolio,
            "decision_flow": {
                "total_steps": self.analyzer.get("total_steps"),
                "approved": self.analyzer.get("approved"),
                "blocked": self.analyzer.get("blocked"),
                "skipped": self.analyzer.get("skipped"),
                "block_reasons": self.analyzer.get("block_reasons", {}),
                "skip_reasons": self.analyzer.get("skip_reasons", {}),
            },
            "setup_quality": {
                "grades": self.analyzer.get("setup_grades", {}),
                "confidence": self.analyzer.get("confidence_histogram", {}),
            },
            "safety": self.analyzer.get("safety_events", {}),
        }
