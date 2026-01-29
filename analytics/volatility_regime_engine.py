class VolatilityRegimeEngine:
    """
    PHASE-112.2 — VOLATILITY REGIME FILTER

    Uses ATR distribution to classify market regime.
    """

    LOW_VOL_THRESHOLD = 0.6
    HIGH_VOL_THRESHOLD = 1.8

    @staticmethod
    def classify(current_atr: float, atr_history: list[float]) -> str:
        if not atr_history or len(atr_history) < 10:
            return "UNKNOWN"

        median_atr = sorted(atr_history)[len(atr_history) // 2]

        ratio = current_atr / median_atr if median_atr > 0 else 1.0

        if ratio < VolatilityRegimeEngine.LOW_VOL_THRESHOLD:
            return "DEAD"

        if ratio > VolatilityRegimeEngine.HIGH_VOL_THRESHOLD:
            return "CHAOTIC"

        return "TRADEABLE"
