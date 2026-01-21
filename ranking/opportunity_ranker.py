# ranking/opportunity_ranker.py

from typing import List, Dict


def rank_opportunities(
    decisions: List[dict],
    *,
    top_n: int = 3
) -> List[dict]:
    """
    Rank trading opportunities using trust-aware scoring.

    READ-ONLY:
    - Does NOT modify decisions
    - Adds score fields only
    """

    ranked = []

    for d in decisions:
        if not d or not isinstance(d, dict):
            continue

        if not d.get("approved"):
            continue

        confidence = d.get("confidence") or 0.0
        trust = d.get("trust_score")

        # neutral trust if unseen
        trust = trust if trust is not None else 0.5

        # regime boost (simple, explainable)
        regime = str(d.get("regime"))
        regime_bonus = 0.1 if "TREND" in regime else 0.0

        # final score
        score = round(
            (confidence * 0.6) +
            (trust * 0.3) +
            regime_bonus,
            4
        )

        ranked.append({
            **d,
            "rank_score": score,
        })

    # sort by score (descending)
    ranked.sort(key=lambda x: x["rank_score"], reverse=True)

    return ranked[:top_n]
