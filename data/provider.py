# data/provider.py

import time
import requests
import pandas as pd
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from data.ws.candle_router import CandleRouter


class MarketDataProvider:
    """
    Hardened market data provider.

    RULES:
    - NEVER crash engine
    - NEVER raise network errors upward
    - Return None on failure
    """

    BASE_URL = "https://api.bybit.com"

    def __init__(self, exchange_name: str = "bybit", live: bool = False):
        self.live = live
        self.live_mode = live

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

        self.ws_feed = None
        self.router = None
        self._fetch_cache = {}
        self._cache_ttl_seconds = 2.0

    def _ensure_live_router(self) -> None:
        """Live fetch requires a CandleRouter; create lazily if main forgot to wire it."""
        if self.live and self.ws_feed is not None and self.router is None:
            self.router = CandleRouter()
            print(
                "[FETCH] live: router was None — auto-created CandleRouter() "
                "(prefer wiring in main.py for --live)"
            )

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
    ):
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
            print("LOAD_HISTORY INVALID TF:", timeframe)
            return None

        params = {
            "category": "linear",
            "symbol": self._normalize_symbol(symbol),
            "interval": interval_map[timeframe],
            "limit": bars,
        }

        try:
            response = self.session.get(
                f"{self.BASE_URL}/v5/market/kline",
                params=params,
                timeout=8,
            )

            if response.status_code != 200:
                print("LOAD_HISTORY BAD STATUS:", response.status_code)
                return None

            payload = response.json()
            rows = payload.get("result", {}).get("list")

            if not rows:
                print("LOAD_HISTORY EMPTY ROWS")
                return None

            rows.reverse()
            return rows

        except Exception as error:
            print("LOAD_HISTORY ERROR:", error)
            return None

    # --------------------------------------------------
    # LIVE BRIDGE — DEBUG ENABLED
    # --------------------------------------------------
    def fetch_ohlcv(
        self,
        symbol: str,
        timeframe: str,
        limit: int = 200,
    ):
        result = self.load_history(symbol, timeframe, limit)

        print(
            "FETCH RESULT:",
            symbol,
            timeframe,
            type(result),
            len(result) if result else 0,
        )

        return result

    # --------------------------------------------------
    # FETCH WRAPPER (PIPELINE ENTRY)
    # --------------------------------------------------
    def fetch(
        self,
        symbol: str,
        timeframe: str,
        limit: int = 200,
    ):
        cache_key = (symbol, timeframe, limit, self.live)
        now = time.time()
        cached = self._fetch_cache.get(cache_key)
        if cached and (now - cached["ts"]) <= self._cache_ttl_seconds:
            return cached["df"]

        if self.live:
            if not self.ws_feed:
                print("[FETCH] live=True but ws_feed is missing — cannot load OHLCV")
                return None

            self._ensure_live_router()
            if not self.router:
                print(
                    "[FETCH] live=True but router unavailable after _ensure_live_router"
                )
                return None

            df = self.router.get_safe_df(
                provider=self,
                symbol=symbol,
                timeframe=timeframe,
                limit=limit,
            )

            if df is None:
                print(f"[ROUTER] {symbol} {timeframe} → df=None")
                return None

            if df.empty:
                print(f"[ROUTER] {symbol} {timeframe} → df.empty")
                return None

            print(
                "FETCH RESULT:",
                symbol,
                timeframe,
                type(df),
                len(df),
            )

            self._fetch_cache[cache_key] = {"ts": now, "df": df}
            return df

        rows = self.fetch_ohlcv(symbol, timeframe, limit)
        if not rows:
            return None

        try:
            df = pd.DataFrame(
                rows,
                columns=[
                    "timestamp",
                    "open",
                    "high",
                    "low",
                    "close",
                    "volume",
                    "turnover",
                ],
            )

            df["timestamp"] = pd.to_datetime(
                df["timestamp"].astype(int),
                unit="ms",
            )

            df[["open", "high", "low", "close", "volume"]] = df[
                ["open", "high", "low", "close", "volume"]
            ].astype(float)

            # 🔥 CRITICAL FIX: Indexing, Sorting, and Deduplication
            df.set_index("timestamp", inplace=True)
            df.sort_index(inplace=True)
            
            # 🧪 ADD DEBUG (TEMP)
            print(f"[{symbol}] INDEX TYPE: {type(df.index)}")
            print(f"[{symbol}] IS SORTED: {df.index.is_monotonic_increasing}")
            print(f"[{symbol}] DUPLICATES: {df.index.duplicated().sum()}")
            
            # 🛡️ SAFETY: Remove duplicates and NaNs
            df = df[~df.index.duplicated(keep="last")]
            df.dropna(inplace=True)

            self._fetch_cache[cache_key] = {"ts": now, "df": df}
            return df

        except Exception as error:
            print("FETCH DF CONVERSION ERROR:", error)
            return None

    # --------------------------------------------------
    # MARKET METADATA (SAFE)
    # --------------------------------------------------
    def fetch_markets(self):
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