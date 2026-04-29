# signals/confidence/engine.py

from signals.confidence.components import (
    trend_score,
    momentum_score,
    rsi_score,
    volatility_score,
)

def calculate_confidence(df, signal_payload, htf_bias=None):
    """
    PHASE-116 — CONFIDENCE AGGREGATION ENGINE (REFACTORED)
    
    Standardized Output Protocol:
    Returns: (float, dict) -> (final_score, component_breakdown)
    """

    # 1. Component Extraction
    strength = signal_payload.get("strength", "weak")
    
    # ✅ Safety-Wrapped Component Calls
    trend = trend_score(df)
    momentum = momentum_score(df)
    rsi = rsi_score(df)
    volatility = volatility_score(df)

    # Derive Regime Score from htf_bias
    # TRENDING = 1.0, RANGING/UNKNOWN = 0.5
    regime_name = str(htf_bias).upper()
    regime_score = 1.0 if "TRENDING" in regime_name else 0.5

    # 2. Component Breakdown (For Telemetry & Logs)
    breakdown = {
        "trend": round(trend, 2),
        "momentum": round(momentum, 2),
        "rsi": round(rsi, 2),
        "volatility": round(volatility, 2),
        "regime": regime_score
    }

    # --------------------------------------------------
    # 🔥 FIX 1 — NEW CONFIDENCE AGGREGATION (REALISTIC)
    # --------------------------------------------------
    # Using weighted coefficients to prioritize Trend and Momentum
    weighted_score = (
        0.30 * trend +
        0.25 * momentum +
        0.15 * rsi +
        0.15 * volatility +
        0.15 * regime_score
    )

    # Apply Strength Modifiers
    if strength == "weak":
        weighted_score *= 0.7

    # Apply HTF Alignment Boost
    if "TRENDING" in regime_name:
        weighted_score *= 1.2

    # 🧠 FIX 5 — CONFIDENCE ENGINE DEBUG
    # Expose the internal math to identify distribution patterns
    print(f"CONF DEBUG → weighted_score: {weighted_score:.4f} | regime: {regime_name}") 

    # 🔥 FINAL CLAMP & EXPANSION
    # Ensure math stays within 0.0 - 1.0 range
    final_score = max(min(weighted_score, 1.0), 0.0)

    # 3. 🎯 Standardized Return
    return round(float(final_score), 4), breakdown