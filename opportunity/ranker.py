# opportunity/ranker.py

GRADE_BASE_SCORE = {
    "A": 1.00,
    "B": 0.75,
    "C": 0.40,
    "F": 0.00
}

REGIME_FACTOR = {
    "TRENDING": 1.00,
    "RANGING": 0.70
}

MIN_SCORE = 0.35


def rank_opportunities(decisions: list, safety_state: dict, top_n: int = 3):
    """
    Phase-26 Opportunity Ranking Engine

    - Pure function
    - No side effects
    - No decision mutation
    """

    ranked = []

    # 🛑 HARD SAFETY FILTER
    if (
        safety_state.get("paused")
        or safety_state.get("daily_loss_hit")
        or safety_state.get("consecutive_loss_hit")
    ):
        return []

    for d in decisions:
        if not d or not d.get("approved"):
            continue

        grade = d.get("setup_grade")
        confidence = d.get("confidence", 0.0)
        regime = d.get("regime")

        base = GRADE_BASE_SCORE.get(grade, 0.0)
        if base == 0.0:
            continue

        regime_factor = REGIME_FACTOR.get(str(regime), 0.0)
        if regime_factor == 0.0:
            continue

        score = base * confidence * regime_factor

        if score < MIN_SCORE:
            continue

        ranked.append({
            "symbol": d.get("symbol"),
            "timeframe": d.get("timeframe"),
            "signal": d.get("signal"),
            "score": round(score, 3),
            "grade": grade,
            "confidence": confidence,
            "regime": str(regime),
            "verdict": d.get("verdict").name if d.get("verdict") else None
        })

    ranked.sort(key=lambda x: x["score"], reverse=True)

    return ranked[:top_n]
