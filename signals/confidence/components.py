def trend_score(df):
    if df["SMA_50"].iloc[-1] > df["SMA_200"].iloc[-1]:
        return 1.0
    if df["SMA_50"].iloc[-1] < df["SMA_200"].iloc[-1]:
        return 0.0
    return 0.5


def momentum_score(df):
    macd = df["MACD"].iloc[-1]
    signal = df["MACD_signal"].iloc[-1]
    return min(max((macd - signal) * 5, 0), 1)


def rsi_score(df):
    rsi = df["RSI"].iloc[-1]
    if 40 <= rsi <= 60:
        return 1.0
    if rsi < 30 or rsi > 70:
        return 0.0
    return 0.5


def volatility_score(df):
    atr = df["ATR"].iloc[-1]
    atr_mean = df["ATR"].rolling(50).mean().iloc[-1]
    return 1.0 if atr < atr_mean * 1.5 else 0.3


def htf_bias_score(signal, htf_bias):
    if htf_bias is None:
        return 0.5
    return 1.0 if signal == htf_bias else 0.0
