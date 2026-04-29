# ranking/opportunity_ranker.py

from typing import List, Dict
import logging

from ranking.weights import RANKING_WEIGHTS
from ranking.scorer import score_signal

logger = logging.getLogger("MIE")

class OpportunityRanker:
    """
    PHASE-117 — SIGNAL RANKING ENGINE

    Orders approved signals by relative opportunity strength.

    RESPONSIBILITIES:
    - Takes finalized decisions
    - Computes rank_score using setup grade and ICT confluence
    - Returns ordered list (descending)
    - ✅ FIXED: Now preserves full decision context for downstream execution.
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

            # Only rank signals that passed the initial filters/gates
            if not d.get("approved"):
                continue

            # --------------------------------------------------
            # ✅ PHASE-117 SCORING LOGIC (STRICT WEIGHTING)
            # --------------------------------------------------
            score = 0.0

            # 1. Setup Grade Weighting
            setup_grade = d.get("setup_grade")
            if setup_grade == "A":
                score += 0.4
            elif setup_grade == "B":
                score += 0.2

            # 2. Flow Score Contribution (Capped at 0.3)
            flow_score = d.get("flow_score")
            if flow_score:
                try:
                    score += min(float(flow_score) / 100, 0.3)
                except (ValueError, TypeError):
                    pass

            # 3. ICT Market Structure Shift Bonus
            if d.get("ict_mss"):
                score += 0.2

            # --------------------------------------------------
            # ✅ FIX 3: STRONGER INTEGRATION & CONFIDENCE WEIGHTING
            # --------------------------------------------------
            base_score = score_signal(d, RANKING_WEIGHTS)
            
            # Weighted Blend: Internal components (score) + Scorer context + Confidence
            final_score = (
                score +
                (base_score * 0.3) +
                (float(d.get("confidence") or 0) * 0.4)
            )

            # --------------------------------------------------
            # TRANSPARENCY METADATA
            # --------------------------------------------------
            factor_breakdown = {
                "confidence": round(float(d.get("confidence") or 0.0), 4),
                "trust_score": round(float(d.get("trust_score") or 0.0), 4),
                "rr": round(float(d.get("rr") or 0.0), 4),
                "flow_score": round(float(d.get("flow_score") or 0.0), 4),
                "setup_grade": setup_grade,
                "ict_mss": bool(d.get("ict_mss"))
            }

            # --------------------------------------------------
            # ✅ PERSIST FULL DATA
            # --------------------------------------------------
            new_d = d.copy()
            new_d["rank_score"] = round(final_score, 4)
            new_d["rank_factors"] = factor_breakdown

            ranked.append(new_d)

        # --------------------------------------------------
        # SORT (DESCENDING)
        # --------------------------------------------------
        # Higher score = Better opportunity
        ranked.sort(key=lambda x: x["rank_score"], reverse=True)

        if top_n is not None:
            return ranked[:top_n]

        return ranked