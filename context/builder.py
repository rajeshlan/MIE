# context/builder.py

from dataclasses import dataclass
from typing import Optional

from data.provider import MarketDataProvider
from data.storage import MarketDataStorage


@dataclass
class MarketContext:
    symbol: str
    timeframe: str
    df: any
    regime: Optional[str] = None


class ContextBuilder:
    """
    Canonical context builder for LIVE / REPLAY / BACKTEST.
    Adapts to the actual MarketDataProvider implementation.
    """

    def __init__(
        self,
        data_provider: MarketDataProvider,
        data_storage: MarketDataStorage,
    ):
        self.provider = data_provider
        self.storage = data_storage

    # --------------------------------------------------
    # 🔌 Provider Adapter Layer
    # --------------------------------------------------
    def _load_ohlcv(self, *, symbol: str, timeframe: str, bars: int):
        if hasattr(self.provider, "fetch"):
            return self.provider.fetch(
                symbol=symbol,
                timeframe=timeframe,
                limit=bars,
            )

        if hasattr(self.provider, "get_ohlcv"):
            return self.provider.get_ohlcv(
                symbol=symbol,
                timeframe=timeframe,
                limit=bars,
            )

        if hasattr(self.provider, "get_klines"):
            return self.provider.get_klines(
                symbol=symbol,
                timeframe=timeframe,
                limit=bars,
            )

        if hasattr(self.provider, "fetch_ohlcv"):
            return self.provider.fetch_ohlcv(
                symbol=symbol,
                timeframe=timeframe,
                limit=bars,
            )

        if hasattr(self.provider, "load_history"):
            return self.provider.load_history(
                symbol=symbol,
                timeframe=timeframe,
                bars=bars,
            )

        raise RuntimeError(
            "MarketDataProvider has no compatible OHLCV method "
            "(expected one of: get_ohlcv, get_klines, fetch_ohlcv, load_history)"
        )

    # --------------------------------------------------
    # 🧠 Build Market Context
    # --------------------------------------------------
    def build(self, *, symbol: str, timeframe: str, bars: int):

        # --------------------------------------------------
        # 1️⃣ Load candles via adapter
        # --------------------------------------------------
        df = self._load_ohlcv(
            symbol=symbol,
            timeframe=timeframe,
            bars=bars,
        )

        # 🔥 STEP — Fetch failed
        if df is None:
            print(f"[CONTEXT] {symbol} {timeframe} | fetch returned None")
            return None

        if len(df) == 0:
            print(f"[CONTEXT] {symbol} {timeframe} | empty dataframe")
            return None

        # 🔥 STEP — Fetch success
        print(f"[CONTEXT] {symbol} {timeframe} | df_len={len(df)}")

        # --------------------------------------------------
        # 2️⃣ Persist snapshot (optional)
        # --------------------------------------------------
        if self.storage:
            self.storage.store_snapshot(
                symbol=symbol,
                timeframe=timeframe,
                df=df,
            )

        # --------------------------------------------------
        # 3️⃣ Return canonical context
        # --------------------------------------------------
        return MarketContext(
            symbol=symbol,
            timeframe=timeframe,
            df=df,
        )
