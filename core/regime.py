def detect_regime(df):
    """
    Simple regime detection:
    - BULL: price > SMA200
    - BEAR: price < SMA200
    """
    price = df["close"].iloc[-1]
    sma200 = df["SMA_200"].iloc[-1]

    if price > sma200:
        return "BULL"
    elif price < sma200:
        return "BEAR"
    return "NEUTRAL"
