# execution/atr_engine.py

from typing import Optional
import pandas as pd


class ATREngine:
    """
    PHASE-109 — REAL ATR ENGINE

    ✔ Computes ATR from real OHLCV candles
    ✔ Stateless & deterministic
    ✔ Safe for LIVE_DRY_RUN
    ✔ Called ONCE at entry
    """

    DEFAULT_PERIOD = 14
    MIN_ATR_FALLBACK_RATIO = 0.002  # 0.2% of price (safety)

    @staticmethod
    def compute(
        *,
        symbol: str,
        timeframe: str,
        data_provider,
        period: int = DEFAULT_PERIOD,
    ) -> Optional[float]:
        """
        Returns ATR value (float) or None if unavailable.
        """

        try:
            df = data_provider.fetch(
                symbol=symbol,
                timeframe=timeframe,
                limit=period + 2,
            )

            if df is None or df.empty or len(df) < period + 1:
                return None

            # Ensure numeric
            df = df.copy()
            df["high"] = pd.to_numeric(df["high"])
            df["low"] = pd.to_numeric(df["low"])
            df["close"] = pd.to_numeric(df["close"])

            # --------------------------------------------------
            # TRUE RANGE CALCULATION
            # --------------------------------------------------
            prev_close = df["close"].shift(1)

            tr = pd.concat(
                [
                    df["high"] - df["low"],
                    (df["high"] - prev_close).abs(),
                    (df["low"] - prev_close).abs(),
                ],
                axis=1,
            ).max(axis=1)

            atr = tr.rolling(window=period).mean().iloc[-1]

            if atr is None or atr <= 0:
                return None

            # ✅ NO ROUNDING HERE (Preserve precision)
            return float(atr)

        except Exception as e:
            print(f"⚠️ ATR COMPUTE FAILED | {symbol} | {e}")
            return None

    # --------------------------------------------------
    # SAFE FALLBACK (USED ONLY IF ATR IS MISSING)
    # --------------------------------------------------
    @staticmethod
    def fallback_from_price(price: float) -> float:
        """
        Conservative ATR fallback based on price.
        Used ONLY if real ATR is unavailable.
        """

        # ✅ NO ROUNDING HERE (Let execution layer handle formatting)
        return price * ATREngine.MIN_ATR_FALLBACK_RATIO
