# indicators/engine.py

from indicators.macd import apply_macd


class IndicatorEngine:
    """
    Enriches dataframe with all required indicators.
    Indicators are computed ONCE per dataframe slice.
    """

    def enrich(self, df):
        if df is None or len(df) == 0:
            return df

        df = df.copy()

        # -----------------------------
        # MACD
        # -----------------------------
        df = apply_macd(df)

        # -----------------------------
        # RSI (14)
        # -----------------------------
        delta = df["close"].diff()
        gain = delta.clip(lower=0)
        loss = -delta.clip(upper=0)

        avg_gain = gain.rolling(14).mean()
        avg_loss = loss.rolling(14).mean()

        rs = avg_gain / avg_loss
        df["RSI"] = 100 - (100 / (1 + rs))

        return df
