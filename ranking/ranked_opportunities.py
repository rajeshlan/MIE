# ranking/ranked_opportunities.py

from typing import List, Dict


def rank_opportunities(results: List[Dict]) -> List[Dict]:
    """
    Bias-aware, trust-aware opportunity ranking (PHASE-42.2).

    Score =
        confidence * 0.5 +
        trust      * 0.3 +
        bias_norm  * 0.2

    where:
        bias ∈ [-1, 1] → bias_norm = (bias + 1) / 2 ∈ [0, 1]

    Only approved decisions are ranked.
    """

    ranked = []

    for r in results:
        if not r:
            continue

        if not r.get("approved"):
            continue

        confidence = r.get("confidence") or 0.0
        trust = r.get("trust_score") or 0.5
        bias = r.get("regime_bias", 0.0)

        # --------------------------------------------------
        # 🧠 PHASE-42.2 SCORING
        # --------------------------------------------------
        score = (
            confidence * 0.5 +
            trust * 0.3 +
            ((bias + 1) / 2) * 0.2
        )

        ranked.append({
            **r,
            "score": round(score, 3),
        })

    ranked.sort(key=lambda x: x["score"], reverse=True)
    return ranked
