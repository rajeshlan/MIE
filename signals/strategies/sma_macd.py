# signals/strategies/sma_macd.py

from indicators.regime import MarketRegime
import logging

logger = logging.getLogger("MIE")

def evaluate(df, context=None):
    """
    SMA + MACD strategy - PHASE-196 Updated Logic
    
    ✔ 🧠 1% VALUE ZONE: Rejects any entry > 1% away from EMA50 (No Chasing).
    ✔ RSI ENTRY FIX: Strict 70/30 caps on Momentum/Continuation.
    ✔ PULLBACK LOGIC: Enters near EMA50 when MACD is in 'counter-trend' phase.
    """

    regime = getattr(context, "regime", None)
    symbol = getattr(context, "symbol", "UNKNOWN")

    if df is None or len(df) < 2:
        return None

    # -----------------------------
    # CORE DATA POINTS
    # -----------------------------
    price = df["close"].iloc[-1]
    prev_high = df["high"].iloc[-2]
    prev_low = df["low"].iloc[-2]
    
    ema50 = df["EMA_50"].iloc[-1]
    ema200 = df["EMA_200"].iloc[-1]
    
    macd_now = df["MACD"].iloc[-1]
    signal_now = df["MACD_SIGNAL"].iloc[-1]
    macd_prev = df["MACD"].iloc[-2]
    signal_prev = df["MACD_SIGNAL"].iloc[-2]
    
    macd_hist = df["MACD_HIST"].iloc[-1]
    macd_hist_prev = df["MACD_HIST"].iloc[-2]
    
    # RSI for Overextension & Ranging Logic
    rsi = df["RSI"].iloc[-1] if "RSI" in df.columns else 50

    # -----------------------------
    # LOGIC HELPERS
    # -----------------------------
    macd_cross_up = macd_prev < signal_prev and macd_now > signal_now
    macd_cross_down = macd_prev > signal_prev and macd_now < signal_now
    
    trend_up = ema50 > ema200
    trend_down = ema50 < ema200

    # --------------------------------------------------
    # 🧠 5. ENTRY QUALITY FIX (VALUE ZONE)
    # --------------------------------------------------
    # Calculated distance from EMA50
    ema_dist_pct = abs(price - ema50) / price
    
    # If price is > 1% away from EMA, it's a "Late Entry"
    is_late_entry = ema_dist_pct > 0.01 

    # Adaptive Pullback Logic (1.5% distance threshold for pullbacks)
    near_ema50 = ema_dist_pct < 0.015

    # 📉 DEBUG VISIBILITY
    print(
        f"STRAT CHECK | {symbol} | Dist: {ema_dist_pct:.2%} | "
        f"Late: {is_late_entry} | RSI: {rsi:.1f}"
    )

    # ==================================================
    # 📊 REGIME: RANGING — RSI MEAN REVERSION
    # ==================================================
    if regime == MarketRegime.RANGING:
        if rsi < 28:
            return {
                "signal": "BUY",
                "strength": "moderate",
                "grade": "B",
                "notes": ["RSI Oversold in Range"],
            }
        elif rsi > 72:
            return {
                "signal": "SELL",
                "strength": "moderate",
                "grade": "B",
                "notes": ["RSI Overbought in Range"],
            }
        return None

    # ==================================================
    # 🎯 TREND PULLBACK LOGIC
    # ==================================================
    # Pullbacks are inherently "In Value," so we use the near_ema50 filter
    
    if trend_up and near_ema50 and macd_hist > -0.5:
        if rsi < 25: return None # Exhaustion check
        return {
            "signal": "BUY",
            "strength": "strong",
            "grade": "A",
            "notes": ["Uptrend Pullback"],
        }

    if trend_down and near_ema50 and macd_hist < 0.5:
        if rsi > 75: return None # Exhaustion check
        return {
            "signal": "SELL",
            "strength": "strong",
            "grade": "A",
            "notes": ["Downtrend Pullback"],
        }

    # ==================================================
    # 🚀 MOMENTUM & CONTINUATION (STRICT ENTRY)
    # ==================================================
    
    # 🔥 Apply the "Late Entry" filter to Momentum and Continuation
    if is_late_entry:
        # We don't log an error, just silently skip to prevent FOMO trades
        return None

    # LONG MOMENTUM
    if trend_up and macd_hist > macd_hist_prev and macd_hist > 0 and price > ema50:
        if rsi > 70: return None # Top filter
        return {
            "signal": "BUY",
            "strength": "strong",
            "grade": "A",
            "notes": ["MACD Momentum Expansion"],
        }

    # SHORT MOMENTUM
    if trend_down and macd_hist < macd_hist_prev and macd_hist < 0 and price < ema50:
        if rsi < 30: return None # Bottom filter
        return {
            "signal": "SELL",
            "strength": "strong",
            "grade": "A",
            "notes": ["MACD Momentum Expansion"],
        }

    # STRUCTURE BREAK CONTINUATION
    if trend_up and price > prev_high and macd_hist > macd_hist_prev:
        if rsi > 70: return None
        return {"signal": "BUY", "strength": "moderate", "grade": "B", "notes": ["Structure Break"]}

    if trend_down and price < prev_low and macd_hist < macd_hist_prev:
        if rsi < 30: return None
        return {"signal": "SELL", "strength": "moderate", "grade": "B", "notes": ["Structure Break"]}

    return None