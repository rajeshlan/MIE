#signals/strategies/sma_macd.py

from indicators.regime import MarketRegime


def evaluate(df, context=None):
    """
    SMA + MACD strategy
    Context-aware (PHASE-28)

    DEAD regime:
    - MACD-only mean reversion

    TRENDING / RANGING:
    - Trend pullback continuation using EMA 50/200 + ATR zone + MACD histogram
    - Structure break continuation (PHASE-196)
    """

    regime = getattr(context, "regime", None)

    if df is None or len(df) < 2:
        return None

    # -----------------------------
    # MACD VALUES
    # -----------------------------
    macd_now = df["MACD"].iloc[-1]
    signal_now = df["MACD_SIGNAL"].iloc[-1]

    macd_prev = df["MACD"].iloc[-2]
    signal_prev = df["MACD_SIGNAL"].iloc[-2]

    macd_cross_up = macd_prev < signal_prev and macd_now > signal_now
    macd_cross_down = macd_prev > signal_prev and macd_now < signal_now

    # ==================================================
    # DEAD REGIME — MACD ONLY
    # ==================================================
    if regime == MarketRegime.DEAD:
        if macd_cross_up:
            print(
                f"🧪 [SignalDiagnostics] {context.symbol} | "
                f"MACD BUY in DEAD regime"
            )
            return {
                "signal": "BUY",
                "strength": "weak",
                "grade": "C",
                "notes": ["MACD mean-reversion in DEAD regime"],
            }

        if macd_cross_down:
            print(
                f"🧪 [SignalDiagnostics] {context.symbol} | "
                f"MACD SELL in DEAD regime"
            )
            return {
                "signal": "SELL",
                "strength": "weak",
                "grade": "C",
                "notes": ["MACD mean-reversion in DEAD regime"],
            }

        print(
            f"🧪 [SignalDiagnostics] {context.symbol} | "
            f"MACD evaluated | regime=DEAD | no crossover"
        )
        return None

    # ==================================================
    # TREND PULLBACK LOGIC (EMA 50/200 + ATR + MACD HIST)
    # ==================================================
    price = df["close"].iloc[-1]
    ema50 = df["EMA_50"].iloc[-1]
    ema200 = df["EMA_200"].iloc[-1]
    atr = df["ATR"].iloc[-1]
    macd_hist = df["MACD_HIST"].iloc[-1]

    # ✅ ADDED (Step 1)
    macd_hist_prev = df["MACD_HIST"].iloc[-2]
    prev_high = df["high"].iloc[-2]
    prev_low = df["low"].iloc[-2]

    # Pullback tolerance (ATR based)
    pullback_zone = atr * 0.5

    trend_up = ema50 > ema200
    trend_down = ema50 < ema200

    near_ema50 = abs(price - ema50) <= pullback_zone

    print(
        f"DEBUG {context.symbol} | "
        f"trend_up={trend_up} trend_down={trend_down} "
        f"near_ema50={near_ema50} hist={round(macd_hist,4)}"
    )

    # -----------------------------
    # LONG SETUP (Pullback)
    # -----------------------------
    if trend_up and near_ema50 and macd_hist > 0:
        print(f"🧪 [SignalDiagnostics] {context.symbol} | TREND PULLBACK LONG")
        return {
            "signal": "BUY",
            "strength": "strong",
            "grade": "A",
            "notes": ["Trend pullback continuation"],
        }

    # -----------------------------
    # SHORT SETUP (Pullback)
    # -----------------------------
    if trend_down and near_ema50 and macd_hist < 0:
        print(f"🧪 [SignalDiagnostics] {context.symbol} | TREND PULLBACK SHORT")
        return {
            "signal": "SELL",
            "strength": "strong",
            "grade": "A",
            "notes": ["Trend pullback continuation"],
        }

    # ==================================================
    # CONTINUATION LOGIC (PHASE-196)
    # Break of structure + expanding momentum
    # ==================================================

    # LONG CONTINUATION
    if trend_up and price > prev_high and macd_hist > macd_hist_prev:
        print(f"🧪 [SignalDiagnostics] {context.symbol} | CONTINUATION LONG")
        return {
            "signal": "BUY",
            "strength": "moderate",
            "grade": "B",
            "notes": ["Structure break + momentum expansion"],
        }

    # SHORT CONTINUATION
    if trend_down and price < prev_low and macd_hist < macd_hist_prev:
        print(f"🧪 [SignalDiagnostics] {context.symbol} | CONTINUATION SHORT")
        return {
            "signal": "SELL",
            "strength": "moderate",
            "grade": "B",
            "notes": ["Structure break + momentum expansion"],
        }

    # --------------------------------------------------
    # FINAL STRATEGY TRACE
    # --------------------------------------------------
    print(
        f"🧪 [SignalDiagnostics] {context.symbol} | "
        f"No valid trend pullback or continuation setup | regime={regime}"
    )

    return None
