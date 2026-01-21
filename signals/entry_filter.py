def validate_ltf_entry(signal: str, htf_bias: str) -> bool:
    """
    Enforces HTF → LTF directional alignment.
    """
    if htf_bias == "BULL" and signal == "BUY":
        return True
    if htf_bias == "BEAR" and signal == "SELL":
        return True
    return False
