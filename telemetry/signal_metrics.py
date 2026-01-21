# telemetry/signal_metrics.py

from collections import defaultdict

class SignalTelemetry:
    def __init__(self):
        self.regimes = defaultdict(int)
        self.strategy_attempts = defaultdict(int)
        self.strategy_success = defaultdict(int)
        self.risk_blocks = defaultdict(int)
        self.confidences = []

    def record_regime(self, regime):
        if regime:
            self.regimes[str(regime)] += 1

    def record_strategy_attempt(self, name):
        self.strategy_attempts[name] += 1

    def record_strategy_success(self, name):
        self.strategy_success[name] += 1

    def record_risk_block(self, reason):
        self.risk_blocks[reason] += 1

    def record_confidence(self, confidence):
        if confidence is not None:
            try:
                self.confidences.append(float(confidence))
            except:
                pass

    def summary(self):
        return {
            "regimes": dict(self.regimes),
            "strategy_attempts": dict(self.strategy_attempts),
            "strategy_success": dict(self.strategy_success),
            "risk_blocks": dict(self.risk_blocks),
            "confidence": {
                "count": len(self.confidences),
                "min": min(self.confidences) if self.confidences else None,
                "max": max(self.confidences) if self.confidences else None,
                "avg": (
                    sum(self.confidences) / len(self.confidences)
                    if self.confidences else None
                ),
            },
        }
