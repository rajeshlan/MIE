from enum import Enum
from indicators.regime import MarketRegime

# Confidence thresholds by Grade + Regime
CONFIDENCE_THRESHOLDS = {
    "A": {
        MarketRegime.TRENDING: 0.65,
        MarketRegime.RANGING:  0.75,
        MarketRegime.DEAD:     0.90,
    },
    "B": {
        MarketRegime.TRENDING: 0.70,
        MarketRegime.RANGING:  0.80,
        MarketRegime.DEAD:     0.95,
    },
    "C": {
        MarketRegime.TRENDING: 0.78,
        MarketRegime.RANGING:  0.88,
        MarketRegime.DEAD:     1.00,
    },
    "F": {
        MarketRegime.TRENDING: 0.85,
        MarketRegime.RANGING:  0.95,
        MarketRegime.DEAD:     1.00,
    }
}
