# context/htf_bias.py

import pandas as pd


def detect_htf_bias(df: pd.DataFrame, fast: int = 50, slow: int = 200):
    """
    Read-only higher-timeframe bias detector.

    Returns:
        "BULL" | "BEAR" | "NEUTRAL"
    """

    if df is None or len(df) < slow:
        return "NEUTRAL"

    df = df.copy()

    df["EMA_FAST"] = df["close"].ewm(span=fast).mean()
    df["EMA_SLOW"] = df["close"].ewm(span=slow).mean()

    last_fast = df["EMA_FAST"].iloc[-1]
    last_slow = df["EMA_SLOW"].iloc[-1]

    if last_fast > last_slow:
        return "BULL"
    elif last_fast < last_slow:
        return "BEAR"

    return "NEUTRAL"
