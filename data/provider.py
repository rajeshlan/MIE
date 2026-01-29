# data/provider.py

import time
import requests
import pandas as pd
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# 🔧 REQUIRED
from data.ws.candle_router import CandleRouter


class MarketDataProvider:
    """
    Hardened market data provider.

    RULES:
    - NEVER crash engine
    - NEVER raise network errors upward
    - Return None on failure (caller must handle)
    """

    BASE_URL = "https://api.bybit.com"

    def __init__(self, exchange_name: str = "bybit", live: bool = False):
        self.live = live

        # --------------------------------------------------
        # 🔒 HARDENED HTTP SESSION
        # --------------------------------------------------
        self.session = requests.Session()
        retries = Retry(
            total=3,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["GET"],
            raise_on_status=False,
        )
        adapter = HTTPAdapter(max_retries=retries)
        self.session.mount("https://", adapter)

        # Optional live WS feed (injected externally)
        self.ws_feed = None

        # 🔧 REQUIRED — injected externally
        self.router = None

    # --------------------------------------------------
    # SYMBOL NORMALIZER
    # --------------------------------------------------
    def _normalize_symbol(self, symbol: str) -> str:
        return symbol.replace("/", "") if "/" in symbol else symbol

    # --------------------------------------------------
    # SAFE HISTORICAL FETCH (REPLAY MODE)
    # --------------------------------------------------
    def load_history(
        self,
        symbol: str,
        timeframe: str,
        bars: int = 200,
    ) -> pd.DataFrame | None:

        if self.live:
            return None

        interval_map = {
            "1m": "1",
            "3m": "3",
            "5m": "5",
            "15m": "15",
            "30m": "30",
            "1h": "60",
            "4h": "240",
            "1d": "D",
        }

        if timeframe not in interval_map:
            return None

        params = {
            "category": "linear",
            "symbol": self._normalize_symbol(symbol),
            "interval": interval_map[timeframe],
            "limit": bars,
        }

        try:
            r = self.session.get(
                f"{self.BASE_URL}/v5/market/kline",
                params=params,
                timeout=8,
            )

            if r.status_code != 200:
                return None

            payload = r.json()
            rows = payload.get("result", {}).get("list")
            if not rows:
                return None

            # Bybit returns newest-first
            rows.reverse()

            df = pd.DataFrame(
                rows,
                columns=[
                    "timestamp",
                    "open",
                    "high",
                    "low",
                    "close",
                    "volume",
                    "_",
                ],
            )

            df["timestamp"] = pd.to_datetime(
                df["timestamp"].astype(int),
                unit="ms",
            )

            df[["open", "high", "low", "close", "volume"]] = df[
                ["open", "high", "low", "close", "volume"]
            ].astype(float)

            df["EMA_FAST"] = df["close"].ewm(span=20, adjust=False).mean()
            df["EMA_SLOW"] = df["close"].ewm(span=50, adjust=False).mean()

            return df

        except Exception:
            return None

    # --------------------------------------------------
    # ALIASES
    # --------------------------------------------------
    def fetch_ohlcv(
        self,
        symbol: str,
        timeframe: str,
        limit: int = 200,
    ) -> pd.DataFrame | None:
        return self.load_history(symbol, timeframe, limit)

    # --------------------------------------------------
    # 🔥 MODIFIED FETCH (LIVE PATH ONLY)
    # --------------------------------------------------
    def fetch(
        self,
        symbol: str,
        timeframe: str,
        limit: int = 200,
    ):
        if self.live:
            if not self.ws_feed or not self.router:
                return None

            # WS thread may be alive but not warmed up yet
            if not self.ws_feed.is_alive():
                return None

            df = self.router.get_safe_df(
                provider=self,
                symbol=symbol,
                timeframe=timeframe,
                limit=limit,
            )

            if df is None or df.empty:
                return None

            return df

        return self.fetch_ohlcv(symbol, timeframe, limit)

    # ==================================================
    # PHASE-110.3 — MARKET METADATA (PAPER SAFE)
    # ==================================================
    def fetch_markets(self):
        """
        Returns market metadata for symbol universe selection.
        Paper-safe default implementation.

        NOTE:
        - No live REST calls
        - No auth
        - Can be upgraded later to real Bybit REST
        """

        # ---- TEMP PAPER-SAFE STUB ----
        return [
            {
                "symbol": "BTCUSDT",
                "type": "swap",
                "active": True,
                "volume_usdt": 25_000_000_000,
            },
            {
                "symbol": "ETHUSDT",
                "type": "swap",
                "active": True,
                "volume_usdt": 18_000_000_000,
            },
            {
                "symbol": "SOLUSDT",
                "type": "swap",
                "active": True,
                "volume_usdt": 6_500_000_000,
            },
            {
                "symbol": "BNBUSDT",
                "type": "swap",
                "active": True,
                "volume_usdt": 4_000_000_000,
            },
            {
                "symbol": "XRPUSDT",
                "type": "swap",
                "active": True,
                "volume_usdt": 7_200_000_000,
            },
        ]
