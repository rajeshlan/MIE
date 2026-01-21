# signals/strategies/sma_macd.py

from indicators.regime import MarketRegime


def evaluate(df, context=None):
    """
    SMA + MACD strategy
    Context-aware (PHASE-28)

    DEAD regime:
    - MACD-only mean reversion
    - Lower confidence
    - Still filtered by RiskEngine

    TRENDING / RANGING:
    - Full confirmation logic
    """

    # -----------------------------
    # 🧠 CONTEXT
    # -----------------------------
    regime = getattr(context, "regime", None)

    # -----------------------------
    # 🔒 SAFETY
    # -----------------------------
    if df is None or len(df) < 2:
        return None

    # -----------------------------
    # 📊 MACD VALUES
    # -----------------------------
    macd_now = df["MACD"].iloc[-1]
    signal_now = df["MACD_SIGNAL"].iloc[-1]

    macd_prev = df["MACD"].iloc[-2]
    signal_prev = df["MACD_SIGNAL"].iloc[-2]

    macd_cross_up = macd_prev < signal_prev and macd_now > signal_now
    macd_cross_down = macd_prev > signal_prev and macd_now < signal_now

    # ==================================================
    # ⚠️ DEAD REGIME — MACD ONLY (MEAN REVERSION)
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

        # Explicit diagnostic
        print(
            f"🧪 [SignalDiagnostics] {context.symbol} | "
            f"MACD evaluated | regime=DEAD | no crossover"
        )
        return None

    # ==================================================
    # ✅ NORMAL REGIMES — STANDARD MACD LOGIC
    # ==================================================
    if macd_cross_up:
        return {
            "signal": "BUY",
            "strength": "medium",
            "grade": "B",
            "notes": ["MACD bullish crossover"],
        }

    if macd_cross_down:
        return {
            "signal": "SELL",
            "strength": "medium",
            "grade": "B",
            "notes": ["MACD bearish crossover"],
        }

    # --------------------------------------------------
    # 🧪 FINAL STRATEGY TRACE
    # --------------------------------------------------
    print(
        f"🧪 [SignalDiagnostics] {context.symbol} | "
        f"MACD evaluated | regime={regime} | no entry"
    )

    return None
