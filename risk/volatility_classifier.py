# risk/volatility_classifier.py

def classify_volatility(current_atr: float, atr_history: list[float]) -> str:
    """
    Classifies volatility regime based on ATR distribution.
    """

    if not atr_history or len(atr_history) < 10:
        return "NORMAL"

    median_atr = sorted(atr_history)[len(atr_history) // 2]

    if median_atr <= 0:
        return "NORMAL"

    ratio = current_atr / median_atr

    if ratio > 1.3:
        return "HIGH"

    if ratio < 0.7:
        return "LOW"

    return "NORMAL"
