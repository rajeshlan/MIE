# ranking/ranker.py

import random
from ranking.setup_confidence import SetupConfidence

def rank_decisions(decisions):
    """
    Trust-aware opportunity ranking with Setup Confidence Decay (Phase-121).
    Includes Tie-Breaker Randomness to prevent symbol-bias (Fix 1).
    """

    ranked = []

    for d in decisions:
        # 🛡️ Safety check: If not approved, it doesn't even enter the ranking pool
        if not d.get("approved"):
            continue

        symbol = d.get("symbol", "UNKNOWN")

        # ---------------------------------------------
        # ⏳ SETUP CONFIDENCE HANDLING (DECAY)
        # ---------------------------------------------
        setup_state = d.get(
            "setup_confidence",
            SetupConfidence.init()
        )

        # Decay on every scan: older signals lose priority
        setup_state = SetupConfidence.decay(setup_state)
        d["setup_confidence"] = setup_state
        freshness = setup_state.get("confidence", 1.0)

        # ---------------------------------------------
        # 🧠 CORE SCORING LOGIC
        # ---------------------------------------------
        base_confidence = d.get("confidence") or 0.0
        trust = d.get("trust_score")

        # Calculate base score
        if trust is None:
            # Penalty for unverified strategies
            score = base_confidence * freshness * 0.2
        else:
            score = base_confidence * freshness * trust

        # ---------------------------------------------
        # 🎲 TIE-BREAKER JITTER (FIX)
        # ---------------------------------------------
        # Adds a tiny random variance (0.0001 to 0.009) to break ties 
        # between symbols with identical technical scores.
        jitter = random.uniform(0.0001, 0.009)
        final_score = score + jitter

        print(f"📊 [RANK] {symbol.ljust(6)} | score={final_score:.4f} (base={score:.4f}, fresh={freshness:.2f})")

        ranked.append({
            **d,
            "confidence": round(base_confidence, 3),
            "setup_freshness": round(freshness, 3),
            "score": round(final_score, 4),
            "raw_score": round(score, 4) # Keeping raw score for telemetry
        })

    # ---------------------------------------------
    # 🏁 FINAL SORTING
    # ---------------------------------------------
    # Sort by score DESC. Secondary sort by random jitter (already in score)
    # ensures XRP doesn't win just by being first in the list.
    ranked.sort(key=lambda x: x["score"], reverse=True)
    
    return ranked
