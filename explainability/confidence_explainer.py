def explain_confidence(confidence, breakdown=None):
    if confidence is None:
        return {
            "confidence": None,
            "reason": "Confidence not computable"
        }

    return {
        "confidence": round(confidence, 2),
        "components": breakdown or {},
        "assessment": (
            "High confidence" if confidence >= 0.7 else
            "Moderate confidence" if confidence >= 0.5 else
            "Low confidence"
        )
    }
