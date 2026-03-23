# signals/strategies/sma_macd.py

from indicators.regime import MarketRegime

def evaluate(df, context=None):
    """
    SMA + MACD strategy - PHASE-196 Updated Logic
    
    PULLBACK LOGIC: Enters when price is near EMA50 and MACD is in the 
    'counter-trend' phase (Positive in Downtrend / Negative in Uptrend).
    
    MOMENTUM LOGIC: Enters when price is above/below EMA50 and 
    momentum is expanding in the trend direction.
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

    # Adaptive Pullback Logic (1.5% distance threshold)
    distance = abs(price - ema50) / ema50 if ema50 else 0
    near_ema50 = distance < 0.015

    # -----------------------------
    # 📉 FULL DEBUG VISIBILITY
    # -----------------------------
    print(
        f"TREND CHECK | {symbol} | "
        f"regime={regime.name if regime else 'NONE'} | "
        f"trend_up={trend_up} | near_ema={near_ema50} | "
        f"hist={macd_hist:.4f} | rsi={rsi:.1f}"
    )

    # ==================================================
    # 📊 REGIME: RANGING — RSI MEAN REVERSION
    # ==================================================
    if regime == MarketRegime.RANGING:
        if rsi < 28:
            print(f"📈 RSI LONG | {symbol}")
            return {
                "signal": "BUY",
                "strength": "moderate",
                "grade": "B",
                "notes": ["RSI Oversold (Sub-28) in Ranging Market"],
            }
        elif rsi > 72:
            print(f"📉 RSI SHORT | {symbol}")
            return {
                "signal": "SELL",
                "strength": "moderate",
                "grade": "B",
                "notes": ["RSI Overbought (Post-72) in Ranging Market"],
            }
        return None

    # ==================================================
    # 💀 REGIME: DEAD — MACD CROSS ONLY
    # ==================================================
    if regime == MarketRegime.DEAD:
        if macd_cross_up:
            return {"signal": "BUY", "strength": "weak", "grade": "C", "notes": ["MACD Cross (DEAD)"]}
        if macd_cross_down:
            return {"signal": "SELL", "strength": "weak", "grade": "C", "notes": ["MACD Cross (DEAD)"]}
        return None

    # ==================================================
    # 🎯 TREND PULLBACK LOGIC
    # ==================================================
    
    # LONG PULLBACK: Price near EMA, MACD relaxed (was: trend_up and hist < 0)
    if near_ema50 and macd_hist > -0.5:
        # 🧠 RELAXED OVEREXTENSION FILTER
        if rsi < 25:
            print(f"⛔ SKIP | {symbol} | Long pullback RSI extremely low (<25)")
            return None

        print(f"🧪 [SignalDiagnostics] {symbol} | TREND PULLBACK LONG")
        return {
            "signal": "BUY",
            "strength": "strong",
            "grade": "A",
            "notes": ["Uptrend Pullback Phase Entry"],
        }

    # SHORT PULLBACK: Price near EMA, MACD relaxed (was: trend_down and hist > 0)
    if near_ema50 and macd_hist < 0.5:
        # 🧠 RELAXED OVEREXTENSION FILTER
        if rsi > 75:
            print(f"⛔ SKIP | {symbol} | Short pullback RSI extremely high (>75)")
            return None

        print(f"🧪 [SignalDiagnostics] {symbol} | TREND PULLBACK SHORT")
        return {
            "signal": "SELL",
            "strength": "strong",
            "grade": "A",
            "notes": ["Downtrend Pullback Phase Entry"],
        }

    # ==================================================
    # 🚀 MOMENTUM ENTRY
    # ==================================================
    
    # LONG: Histogram expansion + Price above EMA
    if trend_up and macd_hist > macd_hist_prev and macd_hist > 0 and price > ema50:
        # 🛡️ RELAXED OVEREXTENSION (FIX: 80)
        if rsi > 80:
            print(f"⛔ SKIP | {symbol} | Momentum LONG RSI extremely overextended (>80)")
            return None
            
        print(f"🚀 MOMENTUM LONG | {symbol}")
        return {
            "signal": "BUY",
            "strength": "strong",
            "grade": "A",
            "notes": ["MACD Momentum Expansion (Long)"],
        }

    # SHORT: Histogram expansion + Price below EMA
    if trend_down and macd_hist < macd_hist_prev and macd_hist < 0 and price < ema50:
        # 🛡️ RELAXED OVEREXTENSION (FIX: 20)
        if rsi < 20:
            print(f"⛔ SKIP | {symbol} | Momentum SHORT RSI extremely overextended (<20)")
            return None

        print(f"🚀 MOMENTUM SHORT | {symbol}")
        return {
            "signal": "SELL",
            "strength": "strong",
            "grade": "A",
            "notes": ["MACD Momentum Expansion (Short)"],
        }

    # ==================================================
    # 🏗️ CONTINUATION LOGIC (STRUCTURE BREAK)
    # ==================================================
    if trend_up and price > prev_high and macd_hist > macd_hist_prev:
        # Apply the new 80 cap here as well
        if rsi > 80: 
            print(f"⛔ SKIP | {symbol} | Continuation RSI overextended (>80)")
            return None
        return {
            "signal": "BUY", 
            "strength": "moderate", 
            "grade": "B", 
            "notes": ["Structure break + momentum"]
        }

    if trend_down and price < prev_low and macd_hist < macd_hist_prev:
        # Apply the new 20 cap here as well
        if rsi < 20: 
            print(f"⛔ SKIP | {symbol} | Continuation RSI overextended (<20)")
            return None
        return {
            "signal": "SELL", 
            "strength": "moderate", 
            "grade": "B", 
            "notes": ["Structure break + momentum"]
        }

    return None
