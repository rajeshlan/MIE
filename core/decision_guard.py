class DecisionGuard:
    def __init__(self, min_confidence=0.6):
        self.min_confidence = min_confidence

    def approve(self, decision: dict) -> dict:
        confidence = decision.get("confidence", 0)

        if confidence is None or confidence < self.min_confidence:
            decision["approved"] = False
            decision["guard_reason"] = f"Confidence {confidence:.2f} < {self.min_confidence}"
        else:
            decision["guard_reason"] = "Confidence threshold passed"

        return decision
