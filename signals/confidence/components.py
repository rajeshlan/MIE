# signals/confidence/components.py

import pandas as pd

def trend_score(df: pd.DataFrame) -> float:
    """
    🧠 TREND ALIGNMENT (SMA 50/200)
    Returns 1.0 if bullish, 0.0 if bearish or missing data.
    """
    # 🛡️ SAFETY: Ensure indicators exist
    if "SMA_50" not in df.columns or "SMA_200" not in df.columns:
        return 0.0

    if df["SMA_50"].iloc[-1] > df["SMA_200"].iloc[-1]:
        return 1.0
    return 0.0


def momentum_score(df: pd.DataFrame) -> float:
    """
    🧠 MACD MOMENTUM INTENSITY
    Normalizes the gap between MACD and Signal line.
    """
    # 🛡️ SAFETY: Ensure MACD columns exist
    if "MACD" not in df.columns or "MACD_signal" not in df.columns:
        return 0.5

    macd = df["MACD"].iloc[-1]
    signal = df["MACD_signal"].iloc[-1]
    
    # Scale the difference; capped between 0 and 1
    return min(max((macd - signal) * 5, 0), 1)


def rsi_score(df: pd.DataFrame) -> float:
    """
    🧠 RSI MEAN REVERSION / OVERBOUGHT-OVERSOLD
    Favors the 'Sweet Spot' (40-60) for stable trend continuation.
    """
    # 🛡️ SAFETY: Ensure RSI exists
    if "RSI" not in df.columns:
        return 0.5

    rsi = df["RSI"].iloc[-1]
    
    # 40-60 is the stability zone
    if 40 <= rsi <= 60:
        return 1.0
    # Extreme levels are penalized as high-exhaustion risks
    if rsi < 30 or rsi > 70:
        return 0.0
    return 0.5


def volatility_score(df: pd.DataFrame) -> float:
    """
    🧠 VOLATILITY EXPANSION CHECK
    Uses ATR to detect if current volatility is too high compared to historical mean.
    """
    # 🛡️ SAFETY: Ensure ATR exists
    if "ATR" not in df.columns:
        return 0.5

    atr = df["ATR"].iloc[-1]
    # Calculate historical volatility on the fly if not pre-computed
    atr_rolling = df["ATR"].rolling(50).mean()
    
    if len(atr_rolling) < 50 or pd.isna(atr_rolling.iloc[-1]):
        return 0.5
        
    atr_mean = atr_rolling.iloc[-1]
    
    # If current ATR is > 150% of the mean, it's a 'danger zone' (blow-off top/bottom)
    return 1.0 if atr < atr_mean * 1.5 else 0.3


def htf_bias_score(signal: str, htf_bias) -> float:
    """
    🧠 MULTI-TF DIRECTIONAL ALIGNMENT
    htf_bias can be a string (e.g., 'BUY', 'SELL') or a regime object.
    """
    if htf_bias is None:
        return 0.5
    
    # Handle if htf_bias is a regime object with a .name attribute
    bias_name = getattr(htf_bias, "name", str(htf_bias)).upper()
    signal_name = str(signal).upper()

    return 1.0 if signal_name in bias_name else 0.0