# signals/rules.py

import pandas as pd
from signals.types import Signal


def evaluate_rules(df: pd.DataFrame) -> Signal:
    last = df.iloc[-1]

    if last["SMA_50"] > last["SMA_200"] and last["RSI"] < 70:
        return Signal("BUY", 0.7, "Bullish trend + RSI OK")

    if last["SMA_50"] < last["SMA_200"] and last["RSI"] > 30:
        return Signal("SELL", 0.7, "Bearish trend + RSI OK")

    return Signal("HOLD", 0.4, "No clear edge")
