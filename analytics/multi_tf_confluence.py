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
        """
        ✅ TRACE: Provider is passed from SignalEngine -> QualityScorer -> Here.
        Ensures we can fetch 15m and 1h data for alignment checks.
        """
        self.provider = provider
        self.regime_engine = RegimeEngine()

    def evaluate(self, symbol: str, direction: str) -> dict:
        """
        Evaluates if higher timeframes agree with the local signal direction.
        direction: 'LONG' or 'SHORT'
        """

        alignment = {}
        score = 0.0

        for tf in self.HIGHER_TFS:
            # 1. Fetch data for the specific higher timeframe
            df = self.provider.fetch(symbol, tf, limit=120)
            
            if df is None or df.empty:
                alignment[tf] = "UNKNOWN"
                continue

            # ✅ FIX: Using the correct engine method signature
            # Assuming 'detect' is the standard entry point for your RegimeEngine
            regime = self.regime_engine.evaluate(df)

            # 2. Alignment Logic
            # Note: We check regime.direction (BULL/BEAR) against our intent
            regime_dir = getattr(regime, "direction", "NEUTRAL")

            if regime_dir == "BULL" and direction == "LONG":
                alignment[tf] = "ALIGNED"
                score += 0.2
            elif regime_dir == "BEAR" and direction == "SHORT":
                alignment[tf] = "ALIGNED"
                score += 0.2
            elif regime_dir in ["BULL", "BEAR"]:
                # If it's a trend but the WRONG trend, we penalize heavily
                alignment[tf] = "OPPOSED"
                score -= 0.4
            else:
                alignment[tf] = "NEUTRAL"
                score += 0.0

        # 3. Hard Reject Logic
        # If both 15m and 1h are actively fighting the trade, we kill the score.
        if score <= -0.6:
            score = 0.0

        return {
            "alignment": alignment,
            "confluence_score": round(max(score, 0.0), 3),
            "htf_regime": {tf: alignment[tf] for tf in alignment}
        }