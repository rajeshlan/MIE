# signals/confidence.py

from typing import Dict
import pandas as pd


def calculate_confidence(df: pd.DataFrame, signal: str) -> Dict[str, dict]:
    """
    Scores the quality of a trading signal.

    Returns:
        {
            "confidence": float (0.0 – 1.0),
            "components": Dict[str, float]
        }
    """

    if df is None or df.empty:
        return {"confidence": 0.0, "components": {}}

    score = 0.0
    components: Dict[str, float] = {}

    last = df.iloc[-1]

    # -------------------------
    # 1️⃣ Trend alignment (SMA)
    # -------------------------
    trend_ok = (
        last["SMA_50"] > last["SMA_200"]
        if signal == "BUY"
        else last["SMA_50"] < last["SMA_200"]
    )
    components["trend"] = 0.30 if trend_ok else 0.0
    score += components["trend"]

    # -------------------------
    # 2️⃣ Momentum (MACD)
    # -------------------------
    momentum_ok = (
        last["MACD"] > last["MACD_signal"]
        if signal == "BUY"
        else last["MACD"] < last["MACD_signal"]
    )
    components["momentum"] = 0.30 if momentum_ok else 0.0
    score += components["momentum"]

    # -------------------------
    # 3️⃣ RSI sanity check
    # -------------------------
    rsi = last["RSI"]
    rsi_ok = 30 < rsi < 70
    components["rsi"] = 0.20 if rsi_ok else 0.0
    score += components["rsi"]

    # -------------------------
    # 4️⃣ Volatility sanity (ATR %)
    # -------------------------
    try:
        atr = (
            last["ATR"]
            if "ATR" in df.columns
            else (df["high"] - df["low"]).abs().rolling(14).mean().iloc[-1]
        )

        price = last["close"]
        atr_pct = atr / price if price else 0.0

        volatility_ok = atr_pct < 0.03
        components["volatility"] = 0.20 if volatility_ok else 0.0
        score += components["volatility"]

    except Exception:
        components["volatility"] = 0.0

    return {
        "confidence": round(score, 2),
        "components": components,
    }
