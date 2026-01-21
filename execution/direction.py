# execution/direction.py

def resolve_position(signal: str) -> str:
    """
    Maps signal → execution position
    BUY  → LONG
    SELL → SHORT
    """

    if not signal:
        return None

    s = signal.upper()

    if s == "BUY":
        return "LONG"
    elif s == "SELL":
        return "SHORT"

    return None
