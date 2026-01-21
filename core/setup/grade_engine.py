from core.setup.grade_schema import SetupGrade, GRADE_THRESHOLDS


class SetupGradeEngine:
    def evaluate(
        self,
        signal: dict,
        regime: dict,
        confidence: float
    ) -> dict:
        """
        Returns setup grade and reasoning.
        """

        score = 0.0
        reasons = []

        # 1️⃣ Trend alignment
        if regime.get("trend") == "BULL" and signal["signal"] == "BUY":
            score += 0.3
            reasons.append("Trend aligned")
        elif regime.get("trend") == "BEAR" and signal["signal"] == "SELL":
            score += 0.3
            reasons.append("Trend aligned")
        else:
            reasons.append("Trend mismatch")

        # 2️⃣ Volatility regime
        if regime.get("volatility") == "EXPANSION":
            score += 0.2
            reasons.append("Volatility expansion")
        else:
            reasons.append("Volatility compressed")

        # 3️⃣ Confidence score
        score += min(confidence, 1.0) * 0.3
        reasons.append(f"Confidence contribution: {confidence:.2f}")

        # 4️⃣ Risk approval
        if signal.get("approved"):
            score += 0.2
            reasons.append("Risk approved")

        # 🔍 Final grade
        if score >= GRADE_THRESHOLDS[SetupGrade.A_PLUS]:
            grade = SetupGrade.A_PLUS
        elif score >= GRADE_THRESHOLDS[SetupGrade.A]:
            grade = SetupGrade.A
        elif score >= GRADE_THRESHOLDS[SetupGrade.B]:
            grade = SetupGrade.B
        else:
            grade = SetupGrade.SKIP

        return {
            "grade": grade,
            "score": round(score, 2),
            "reasons": reasons
        }
