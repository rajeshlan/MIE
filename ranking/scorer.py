# ranking/scorer.py

from typing import Any, Dict


# ==================================================
# LEGACY / BASE SCORER (UNCHANGED)
# ==================================================
def score_decision(decision: Any) -> float:
    """
    Supports both dict-based decisions and SymbolScanResult objects.
    Legacy lightweight scorer.
    """

    # --- Attribute-safe access ---
    grade = getattr(decision, "setup_grade", None)
    confidence = getattr(decision, "confidence", 0.0) or 0.0
    verdict = getattr(decision, "verdict", "SKIP")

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


# ==================================================
# PHASE-117 — OPPORTUNITY RANKING SCORER
# ==================================================
def score_signal(decision: Dict, weights: Dict) -> float:
    """
    Computes opportunity ranking score.

    READ-ONLY:
    - Does not mutate decision
    - No normalization or scaling (by design)

    Expected decision fields (optional):
    - signal_quality
    - regime_score
    - volatility_score
    - capital_heat
    - correlation_score
    - trust_score
    """

    score = 0.0

    score += decision.get("signal_quality", 0.0) * weights.get("signal_quality", 0.0)
    score += decision.get("regime_score", 0.0) * weights.get("regime_alignment", 0.0)
    score += decision.get("volatility_score", 0.0) * weights.get("volatility_fitness", 0.0)

    # Inverted penalties (lower is better)
    score += (1 - decision.get("capital_heat", 0.0)) * weights.get("capital_heat", 0.0)
    score += (1 - decision.get("correlation_score", 0.0)) * weights.get(
        "correlation_penalty", 0.0
    )

    # --------------------------------------------------
    # CANONICAL TRUST HANDLING (SAFE)
    # --------------------------------------------------
    trust = decision.get("trust_score")
    if trust is None:
        trust = 0.0

    score += trust * weights.get("trust_score", 0.0)

    return score
