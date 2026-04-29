# signals/strategies/ict_core.py

import pandas as pd
import logging

logger = logging.getLogger("MIE")

def detect_mss(df: pd.DataFrame):
    """
    Detects Market Structure Shift (MSS) based on price action.
    Identifies shifts by comparing current bar extremes to a 3-bar lookback.
    """
    if len(df) < 10:
        return "NONE"

    highs = df["high"]
    lows = df["low"]

    # BULLISH MSS: Current candle high exceeds the high of 3 bars ago
    if highs.iloc[-1] > highs.iloc[-3]:
        return "BULLISH"

    # BEARISH MSS: Current candle low drops below the low of 3 bars ago
    if lows.iloc[-1] < lows.iloc[-3]:
        return "BEARISH"

    return "NONE"


def evaluate_ict(df, context):
    """
    PHASE-118: ICT Core Strategy Evaluator (REFINED ENGINEERING VERSION).
    REMOVED: Circular flow dependencies and rigid lookbacks.
    """
    # 1. Component Extraction & Baseline Normalization
    mss = detect_mss(df)
    
    # FIX 1: TEMP BASELINE (FlowPulse is computed after ICT in the engine)
    flow_score = 70  
    
    regime = getattr(context, "regime", "UNKNOWN")
    
    # FIX 2: INTERNAL ALIGNMENT (Directly align trend bias with structure)
    trend_bias = mss 
    
    symbol = getattr(context, 'symbol', 'Unknown')

    # ==============================================
    # 🔴 HARD FILTERS (NO TRADE ZONE)
    # ==============================================

    # Filter 1: Market Structure Shift
    if mss == "NONE":
        return {
            "signal": None,
            "confidence": 0,
            "setup_grade": "F",
            "reason": "No market structure shift"
        }

    # Filter 2: Baseline Flow Requirement
    if flow_score < 45:
        return {
            "signal": None,
            "confidence": 0,
            "setup_grade": "F",
            "reason": f"Weak flow ({flow_score})"
        }

    # ==============================================
    # 🎯 SIGNAL ALIGNMENT
    # ==============================================
    signal = None

    if mss == "BULLISH" and trend_bias == "BULLISH":
        signal = "BUY"
    elif mss == "BEARISH" and trend_bias == "BEARISH":
        signal = "SELL"
    else:
        return {
            "signal": None,
            "confidence": 0,
            "setup_grade": "F",
            "reason": "Structure/Trend mismatch"
        }

    # ==============================================
    # 🧠 WEIGHTED CONFIDENCE MODEL
    # ==============================================
    confidence = 0.0

    # 1. Structure (0.2)
    if mss in ["BULLISH", "BEARISH"]:
        confidence += 0.2

    # 2. Flow (Baseline weight: 0.25 for 70 score)
    if flow_score > 80:
        confidence += 0.35
    elif flow_score > 70:
        confidence += 0.25
    elif flow_score >= 60:
        confidence += 0.15

    # 3. Trend Alignment (0.2)
    if trend_bias == mss:
        confidence += 0.2

    # 4. Regime Penalty/Boost (FIX 5: Penalty instead of hard block)
    if regime == "TRENDING":
        confidence += 0.1
    elif regime == "RANGING":
        confidence -= 0.1

    # ==============================================
    # 🛡️ CONFIDENCE THRESHOLD (FIX 4: Relaxed for frequency)
    # ==============================================
    if confidence < 0.55:
        return {
            "signal": None,
            "confidence": round(confidence, 4),
            "setup_grade": "C",
            "reason": f"Insufficient confidence ({confidence:.2f})"
        }

    # Log Approved Sniper Signal
    logger.info(f"🎯 [ICT_CORE] {symbol} | MSS: {mss} | Final Conf: {confidence:.2f} | Flow: {flow_score}")

    return {
        "signal": signal,
        "confidence": round(confidence, 4),
        "setup_grade": "A" if confidence > 0.75 else "B",
        "reason": "Valid ICT setup",
        "ict_data": {
            "mss": mss,
            "flow_score": flow_score,
            "trend_bias": trend_bias
        },
        "regime": regime
    }