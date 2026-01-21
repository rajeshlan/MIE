from core.regime.volatility import detect_volatility_regime
from core.regime.liquidity import detect_liquidity_state


class RegimeEngine:
    def evaluate(self, df):
        volatility = detect_volatility_regime(df)
        liquidity = detect_liquidity_state(df)

        trade_allowed = True
        reason = None

        # ❌ Kill trades in bad regimes
        if volatility == "LOW_VOL" and liquidity == "LIQUIDITY_COMPRESSION":
            trade_allowed = False
            reason = "Market compressed — breakout not confirmed"

        return {
            "volatility": volatility,
            "liquidity": liquidity,
            "trade_allowed": trade_allowed,
            "regime_note": reason
        }
