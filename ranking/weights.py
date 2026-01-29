# ranking/weights.py

# ==================================================
# LEGACY / SIGNAL SCORING WEIGHTS (UNCHANGED)
# ==================================================
WEIGHTS = {
    "setup_grade": {
        "A": 40,
        "B": 30,
        "C": 10,
        "F": -20,
        None: 0,
    },
    "confidence": 30,        # scaled 0–30
    "htf_alignment": 15,
    "structure": 10,
    "impulse": 5,
}


# ==================================================
# PHASE-117 — OPPORTUNITY RANKING WEIGHTS
# ==================================================
# Used by OpportunityRanker / score_signal
# Conservative by design — tuned later
# ==================================================
RANKING_WEIGHTS = {
    "signal_quality": 0.30,
    "regime_alignment": 0.20,
    "volatility_fitness": 0.15,
    "capital_heat": 0.15,
    "correlation_penalty": 0.10,
    "trust_score": 0.10,
}
