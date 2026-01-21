import pandas as pd


def detect_liquidity_state(df: pd.DataFrame) -> str:
    """
    Detects liquidity expansion via range + volume
    """
    recent_range = (df["high"] - df["low"]).iloc[-5:].mean()
    avg_range = (df["high"] - df["low"]).rolling(20).mean().iloc[-1]

    recent_vol = df["volume"].iloc[-5:].mean()
    avg_vol = df["volume"].rolling(20).mean().iloc[-1]

    if recent_range > avg_range * 1.2 and recent_vol > avg_vol * 1.2:
        return "LIQUIDITY_EXPANSION"

    if recent_range < avg_range * 0.8:
        return "LIQUIDITY_COMPRESSION"

    return "NEUTRAL"
