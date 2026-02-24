# data/ws/candle_router.py

import pandas as pd


class CandleRouter:
    """
    Converts WS candles into DataFrame for engine.
    Production-safe.
    """

    def get_safe_df(self, *, provider, symbol, timeframe, limit):

        ws = provider.ws_feed

        if not ws:
            return None

        candles = ws.get_candles(symbol, timeframe, limit)

        if not candles or len(candles) < 50:
            return None

        df = pd.DataFrame(candles)

        df["timestamp"] = pd.to_datetime(df["timestamp"], unit="ms")
        df.set_index("timestamp", inplace=True)
        df.sort_index(inplace=True)

        df = df.astype(float)

        return df.tail(limit)