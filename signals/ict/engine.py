from __future__ import annotations

from datetime import datetime, timezone


def _is_kill_zone(ts_utc: datetime) -> bool:
    h = ts_utc.hour
    # London/NY overlap proxy windows in UTC.
    return (7 <= h <= 11) or (13 <= h <= 16)


def evaluate_ict_context(df) -> dict:
    if df is None or len(df) < 30:
        return {
            "mss": None,
            "liquidity_pool_side": "NONE",
            "liquidity_sweep": False,
            "mtf_bias": "NEUTRAL",
            "kill_zone": False,
        }

    view = df.tail(30)
    highs = view["high"]
    lows = view["low"]
    close = view["close"]
    now = datetime.now(timezone.utc)

    swing_high = float(highs.tail(10).max())
    swing_low = float(lows.tail(10).min())
    last_close = float(close.iloc[-1])
    prev_close = float(close.iloc[-2])

    if last_close > swing_high and prev_close <= swing_high:
        mss = "BULLISH_SHIFT"
    elif last_close < swing_low and prev_close >= swing_low:
        mss = "BEARISH_SHIFT"
    else:
        mss = "NONE"

    # Liquidity pool side and sweep proxy.
    upper_pool = float(highs.tail(20).quantile(0.9))
    lower_pool = float(lows.tail(20).quantile(0.1))
    if last_close >= upper_pool:
        pool_side = "BUY_SIDE"
    elif last_close <= lower_pool:
        pool_side = "SELL_SIDE"
    else:
        pool_side = "MID"

    sweep = (float(highs.iloc[-1]) > float(highs.iloc[-2]) and last_close < float(close.iloc[-2])) or (
        float(lows.iloc[-1]) < float(lows.iloc[-2]) and last_close > float(close.iloc[-2])
    )

    # MTF bias proxy via short/long EMA from same frame.
    ema_fast = close.ewm(span=20).mean().iloc[-1]
    ema_slow = close.ewm(span=50).mean().iloc[-1]
    if ema_fast > ema_slow:
        mtf_bias = "BULL"
    elif ema_fast < ema_slow:
        mtf_bias = "BEAR"
    else:
        mtf_bias = "NEUTRAL"

    return {
        "mss": mss,
        "liquidity_pool_side": pool_side,
        "liquidity_sweep": bool(sweep),
        "mtf_bias": mtf_bias,
        "kill_zone": _is_kill_zone(now),
    }
