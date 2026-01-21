def score_decision(decision):
    """
    Supports both dict-based decisions and SymbolScanResult objects
    """

    # --- Attribute-safe access ---
    grade = getattr(decision, "setup_grade", None)
    confidence = getattr(decision, "confidence", 0.0) or 0.0
    verdict = getattr(decision, "verdict", "SKIP")

    # --- Base score ---
    score = 0.0

    if verdict == "APPROVE":
        score += confidence

    # Grade bonus
    if grade == "A":
        score += 0.3
    elif grade == "B":
        score += 0.2
    elif grade == "C":
        score += 0.1

    return score
