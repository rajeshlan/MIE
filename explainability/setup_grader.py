def grade_setup(confidence: float, passed: int, failed: int):
    """
    Grading logic:
    A = strong confidence + few failures
    F = weak confidence + many failures
    """

    score = confidence or 0.0

    if score >= 0.75 and failed <= 1:
        return "A"
    if score >= 0.65 and failed <= 2:
        return "B"
    if score >= 0.55:
        return "C"
    if score >= 0.45:
        return "D"
    return "F"
