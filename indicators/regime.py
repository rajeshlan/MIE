# indicators/regime.py

import os
from enum import Enum
import pandas as pd

# --------------------------------------------------
# 🔧 PHASE-40 — FORCE REGIME (REPLAY ONLY)
# --------------------------------------------------
FORCED_REGIME = os.getenv("FORCE_REGIME")  # TRENDING | RANGING | DEAD


class MarketRegime(Enum):
    TRENDING = "TRENDING"
    RANGING = "RANGING"
    DEAD = "DEAD"


def detect_market_regime(df: pd.DataFrame) -> MarketRegime:
    """
    Simple regime detection using price expansion & volatility.
    Read-only, deterministic, replay-safe.
    """

    # --------------------------------------------------
    # 🧪 PHASE-40 — FORCE REGIME (REPLAY ONLY)
    # --------------------------------------------------
    if FORCED_REGIME:
        try:
            return MarketRegime[FORCED_REGIME]
        except KeyError:
            pass

    if df is None or len(df) < 50:
        return MarketRegime.DEAD

    recent = df.tail(50)

    high = recent["high"].max()
    low = recent["low"].min()
    close = recent["close"].iloc[-1]

    range_pct = (high - low) / close

    if range_pct > 0.02:
        return MarketRegime.TRENDING
    elif range_pct > 0.008:
        return MarketRegime.RANGING
    else:
        return MarketRegime.DEAD
