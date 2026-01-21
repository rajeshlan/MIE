def rank_decisions(decisions):
    """
    Trust-aware opportunity ranking.
    """

    ranked = []

    for d in decisions:
        if not d.get("approved"):
            continue

        confidence = d.get("confidence") or 0.0
        trust = d.get("trust_score")

        # Trust-weighted score
        if trust is None:
            score = confidence * 0.2
        else:
            score = confidence * trust

        ranked.append({
            **d,
            "score": round(score, 3),
        })

    ranked.sort(key=lambda x: x["score"], reverse=True)
    return ranked
