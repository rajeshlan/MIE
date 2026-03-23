# signals/strategies/rsi_range.py

import pandas as pd

# --------------------------------------------------
# 🎯 RSI RANGE CALIBRATION (PHASE-57.1) — Relaxed thresholds
# --------------------------------------------------
BUY_ZONE = 45   # relaxed from 35
SELL_ZONE = 55  # relaxed from 65


def evaluate(df: pd.DataFrame):
    if df is None or len(df) < 50:
        return None

    if "RSI" not in df.columns:
        return None

    rsi = df["RSI"].iloc[-1]

    # BUY condition (relaxed)
    if rsi <= BUY_ZONE:
        confidence = 0.7 if rsi <= 35 else 0.6
        return {
            "signal": "BUY",
            "confidence": confidence,
            "setup_id": "RSI_RANGE_BUY",
        }

    # SELL condition (relaxed)
    if rsi >= SELL_ZONE:
        confidence = 0.7 if rsi >= 65 else 0.6
        return {
            "signal": "SELL",
            "confidence": confidence,
            "setup_id": "RSI_RANGE_SELL",
        }

    return None
