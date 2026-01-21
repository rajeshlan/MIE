# signals/strategies/rsi_range.py

import pandas as pd

# --------------------------------------------------
# 🎯 RSI RANGE CALIBRATION (PHASE-57.1)
# --------------------------------------------------
BUY_ZONE = 35
SELL_ZONE = 65


def evaluate(df: pd.DataFrame):
    if df is None or len(df) < 50:
        return None

    if "RSI" not in df.columns:
        return None

    rsi = df["RSI"].iloc[-1]

    # BUY condition
    if rsi <= BUY_ZONE:
        confidence = 0.7 if rsi <= 25 else 0.6
        return {
            "signal": "BUY",
            "confidence": confidence,
            "setup_id": "RSI_RANGE_BUY",
        }

    # SELL condition
    if rsi >= SELL_ZONE:
        confidence = 0.7 if rsi >= 75 else 0.6
        return {
            "signal": "SELL",
            "confidence": confidence,
            "setup_id": "RSI_RANGE_SELL",
        }

    return None
