# indicators/engine.py

import pandas as pd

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

        # -----------------------------
        # EMA 50 / EMA 200
        # -----------------------------
        df["EMA_50"] = df["close"].ewm(span=50, adjust=False).mean()
        df["EMA_200"] = df["close"].ewm(span=200, adjust=False).mean()

        # -----------------------------
        # ATR (14)
        # -----------------------------
        high_low = df["high"] - df["low"]
        high_close = (df["high"] - df["close"].shift()).abs()
        low_close = (df["low"] - df["close"].shift()).abs()

        true_range = high_low.combine(high_close, max).combine(low_close, max)
        df["ATR"] = true_range.rolling(14).mean()

        return df
