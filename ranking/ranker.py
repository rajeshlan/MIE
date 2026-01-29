from ranking.setup_confidence import SetupConfidence


def rank_decisions(decisions):
    """
    Trust-aware opportunity ranking
    with setup confidence decay (Phase-121).
    """

    ranked = []

    for d in decisions:
        if not d.get("approved"):
            continue

        # ---------------------------------------------
        # Setup Confidence Handling (Phase-121)
        # ---------------------------------------------
        setup_state = d.get(
            "setup_confidence",
            SetupConfidence.init()
        )

        # decay on every scan
        setup_state = SetupConfidence.decay(setup_state)
        d["setup_confidence"] = setup_state

        freshness = setup_state["confidence"]

        # ---------------------------------------------
        # Existing confidence + trust logic
        # ---------------------------------------------
        base_confidence = d.get("confidence") or 0.0
        trust = d.get("trust_score")

        if trust is None:
            score = base_confidence * freshness * 0.2
        else:
            score = base_confidence * freshness * trust

        ranked.append({
            **d,
            "confidence": round(base_confidence, 3),
            "setup_freshness": round(freshness, 3),
            "score": round(score, 3),
        })

    ranked.sort(key=lambda x: x["score"], reverse=True)
    return ranked
