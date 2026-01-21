# data/ws/candle_router.py

import pandas as pd


class CandleRouter:
    """
    Routes WS candles into engine-safe DataFrames.
    Shadow-safe. No execution logic.
    """

    def get_safe_df(self, *, provider, symbol, timeframe, limit):
        ws = provider.ws_feed

        df = ws.get_dataframe()
        if df is None or df.empty:
            return None

        if len(df) < 50:
            return None

        return df.tail(limit).reset_index(drop=True)
