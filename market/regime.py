from enum import Enum


class MarketRegime(Enum):
    TRENDING = "TRENDING"
    RANGING = "RANGING"
    DEAD = "DEAD"


class MarketRegimeDetector:
    """
    Lightweight regime classifier.
    Uses EMA separation + volatility proxy.
    """

    def detect(self, df):
        if df is None or len(df) < 50:
            return MarketRegime.DEAD

        last = df.iloc[-1]

        ema_fast = last.get("EMA_FAST")
        ema_slow = last.get("EMA_SLOW")

        if ema_fast is None or ema_slow is None:
            return MarketRegime.DEAD

        ema_gap = abs(ema_fast - ema_slow) / last["close"]

        # 🔒 conservative thresholds
        if ema_gap > 0.002:
            return MarketRegime.TRENDING
        elif ema_gap > 0.0008:
            return MarketRegime.RANGING
        else:
            return MarketRegime.DEAD
