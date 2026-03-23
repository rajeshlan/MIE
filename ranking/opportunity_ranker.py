# ranking/opportunity_ranker.py

from typing import List, Dict

from ranking.weights import RANKING_WEIGHTS
from ranking.scorer import score_signal


class OpportunityRanker:
    """
    PHASE-117 — SIGNAL RANKING ENGINE

    Orders approved signals by relative opportunity strength.

    RESPONSIBILITIES:
    - Takes finalized decisions
    - Computes rank_score
    - Returns ordered list (descending)
    """

    @staticmethod
    def rank(
        decisions: List[Dict],
        *,
        top_n: int | None = None,
    ) -> List[Dict]:
        ranked = []

        for d in decisions:
            if not d or not isinstance(d, dict):
                continue

            if not d.get("approved"):
                continue

            # --------------------------------------------------
            # CORE SCORE (trust-aware, weighted)
            # --------------------------------------------------
            score = score_signal(d, RANKING_WEIGHTS)
            factor_breakdown = {
                "confidence": round(float(d.get("confidence") or 0.0), 4),
                "trust_score": round(float(d.get("trust_score") or 0.0), 4),
                "rr": round(float(d.get("rr") or 0.0), 4),
                "flow_score": round(float(d.get("flow_score") or 0.0), 4),
            }

            ranked.append({
                **d,
                "rank_score": round(score, 4),
                "rank_factors": factor_breakdown,
            })

        # --------------------------------------------------
        # SORT (DESCENDING)
        # --------------------------------------------------
        ranked.sort(key=lambda x: x["rank_score"], reverse=True)

        if top_n is not None:
            return ranked[:top_n]

        return ranked
