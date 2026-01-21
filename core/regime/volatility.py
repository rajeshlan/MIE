import pandas as pd
import ta


def detect_volatility_regime(df: pd.DataFrame) -> str:
    """
    Classifies market volatility using ATR compression / expansion
    Self-healing: computes ATR if missing
    """

    df = df.copy()

    if "ATR" not in df.columns:
        df["ATR"] = ta.volatility.average_true_range(
            high=df["high"],
            low=df["low"],
            close=df["close"],
            window=14
        )

    atr = df["ATR"].iloc[-1]
    atr_mean = df["ATR"].rolling(20).mean().iloc[-1]

    if atr > atr_mean * 1.2:
        return "HIGH_VOL"
    elif atr < atr_mean * 0.8:
        return "LOW_VOL"
    else:
        return "NORMAL_VOL"
