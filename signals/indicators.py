import ta


def add_indicators(df):
    df = df.copy()

    # Moving averages
    df["SMA_50"] = ta.trend.sma_indicator(df["close"], window=50)
    df["SMA_200"] = ta.trend.sma_indicator(df["close"], window=200)

    # Momentum
    macd = ta.trend.MACD(df["close"])
    df["MACD"] = macd.macd()
    df["MACD_signal"] = macd.macd_signal()

    # RSI
    df["RSI"] = ta.momentum.rsi(df["close"], window=14)

    # Volatility (THIS WAS MISSING)
    df["ATR"] = ta.volatility.average_true_range(
        df["high"],
        df["low"],
        df["close"],
        window=14
    )

    df.dropna(inplace=True)
    return df
