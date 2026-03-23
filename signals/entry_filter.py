from datetime import datetime, timezone


def validate_ltf_entry(
    signal: str,
    htf_bias: str,
    atr: float | None = None,
    price: float | None = None
) -> bool:
    """
    Entry validation pipeline

    Filters:
    1. Session filter (liquidity hours)
    2. Volatility filter (ATR regime)
    3. HTF → LTF directional alignment
    """

    # --------------------------------
    # SESSION FILTER (liquid hours)
    # --------------------------------

    hour = datetime.now(timezone.utc).hour

    if hour < 7 or hour > 22:
        return False

    # --------------------------------
    # VOLATILITY FILTER
    # --------------------------------

    if atr is not None and price is not None:

        atr_percent = atr / price

        # Skip dead markets
        if atr_percent < 0.004:  # 0.4%
            return False

    # --------------------------------
    # HTF CONFIRMATION
    # --------------------------------

    if htf_bias == "BULL" and signal == "BUY":
        return True

    if htf_bias == "BEAR" and signal == "SELL":
        return True

    return False
