# indicators/macd.py

import pandas as pd


def apply_macd(
    df: pd.DataFrame,
    fast: int = 12,
    slow: int = 26,
    signal: int = 9
) -> pd.DataFrame:
    """
    Applies MACD indicator to dataframe.

    Adds columns:
      - MACD
      - MACD_SIGNAL
      - MACD_HIST
    """

    # 🔒 Safety guard — not enough data yet
    if df is None or len(df) < slow:
        return df

    close = df["close"]

    exp1 = close.ewm(span=fast, adjust=False).mean()
    exp2 = close.ewm(span=slow, adjust=False).mean()

    macd = exp1 - exp2
    signal_line = macd.ewm(span=signal, adjust=False).mean()

    df["MACD"] = macd
    df["MACD_SIGNAL"] = signal_line
    df["MACD_HIST"] = macd - signal_line

    return df
