def compute_htf_bias(df):
    """
    Determines higher-timeframe market bias.
    Requires SMA_200 to be present.
    """
    close = df["close"].iloc[-1]
    sma200 = df["SMA_200"].iloc[-1]

    if close > sma200:
        return "BULL"
    elif close < sma200:
        return "BEAR"
    return "NEUTRAL"
