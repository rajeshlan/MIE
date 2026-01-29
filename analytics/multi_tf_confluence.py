# analytics/multi_tf_confluence.py

from core.regime.regime_engine import RegimeEngine

class MultiTFConfluenceEngine:
    """
    Evaluates multi-timeframe alignment for a signal.
    Does NOT generate signals.
    Only scores alignment.
    """

    HIGHER_TFS = ["15m", "1h"]

    def __init__(self, provider):
        self.provider = provider
        self.regime_engine = RegimeEngine()

    def evaluate(self, symbol: str, direction: str) -> dict:
        """
        direction: LONG or SHORT
        """

        alignment = {}
        score = 0.0

        for tf in self.HIGHER_TFS:
            df = self.provider.fetch(symbol, tf, limit=120)
            if df is None or df.empty:
                alignment[tf] = "UNKNOWN"
                continue

            regime = self.regime_engine.detect(df)

            if regime.direction == "BULL" and direction == "LONG":
                alignment[tf] = "ALIGNED"
                score += 0.2
            elif regime.direction == "BEAR" and direction == "SHORT":
                alignment[tf] = "ALIGNED"
                score += 0.2
            elif regime.direction in ["BULL", "BEAR"]:
                alignment[tf] = "OPPOSED"
                score -= 0.4
            else:
                alignment[tf] = "NEUTRAL"

        # Hard reject if both oppose
        if score <= -0.6:
            score = 0.0

        return {
            "alignment": alignment,
            "confluence_score": round(max(score, 0.0), 3)
        }
