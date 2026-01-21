from indicators.regime import MarketRegime

def calculate_position_size(confidence: float, regime: MarketRegime) -> float:
    """
    Returns position size as fraction of account (0.0 – 1.0)
    """

    if regime == MarketRegime.DEAD:
        return 0.0

    if regime == MarketRegime.RANGING:
        return round(min(0.25, confidence * 0.3), 2)

    if regime == MarketRegime.TRENDING:
        return round(min(0.5, confidence * 0.6), 2)

    return 0.0
