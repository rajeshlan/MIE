# signals/confidence/engine.py

from signals.confidence.components import (
    trend_score,
    momentum_score,
    rsi_score,
    volatility_score,
)


def calculate_confidence(df, signal_payload, htf_bias=None):
    """
    Returns:
        total_confidence (float)
        breakdown (dict)
    """

    # 🧠 STEP-3 — Read strength from signal payload
    strength = signal_payload.get("strength", "weak")
    signal = signal_payload.get("signal")

    trend = trend_score(df, signal, htf_bias)
    momentum = momentum_score(df, signal)
    rsi = rsi_score(df)
    volatility = volatility_score(df)

    breakdown = {
        "trend": trend,
        "momentum": momentum,
        "rsi": rsi,
        "volatility": volatility,
    }

    # Base weighted confidence
    confidence = (
        trend * 0.35 +
        momentum * 0.35 +
        rsi * 0.10 +
        volatility * 0.20
    )

    # 🛠 Strength safety dampener
    if strength == "weak":
        confidence *= 0.7

    return round(confidence, 2), breakdown
