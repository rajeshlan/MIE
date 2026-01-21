def grade_from_score(score: float):
    if score >= 0.75:
        return "A"
    elif score >= 0.6:
        return "B"
    elif score >= 0.45:
        return "C"
    else:
        return "D"
