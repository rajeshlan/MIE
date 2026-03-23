import json
import threading
import time
from collections import deque

import pandas as pd
import websocket


class WSCandleFeed:
    """
    WebSocket-only candle feed for LIVE mode (shadow-only).

    - NO REST
    - NO execution
    - Produces OHLCV candles identical to replay format
    - Safe to use under recovery / shadow modes
    """

    def __init__(
        self,
        symbol: str,
        timeframe: str = "1m",
        max_bars: int = 500,
    ):
        self.symbol = symbol.replace("/", "")
        self.timeframe = timeframe
        self.max_bars = max_bars

        self._bars = deque(maxlen=max_bars)
        self._lock = threading.Lock()

        self._ws = None
        self._thread = None
        self._running = False

    # --------------------------------------------------
    # START WS FEED
    # --------------------------------------------------
    def start(self):
        if self._running:
            return

        self._running = True

        self._thread = threading.Thread(
            target=self._run_ws,
            daemon=True,
        )
        self._thread.start()

    # --------------------------------------------------
    # STOP WS FEED
    # --------------------------------------------------
    def stop(self):
        self._running = False
        if self._ws:
            try:
                self._ws.close()
            except Exception:
                pass

    # --------------------------------------------------
    # WS LOOP
    # --------------------------------------------------
    def _run_ws(self):
        url = "wss://stream.bybit.com/v5/public/linear"

        def on_open(ws):
            subscribe_msg = {
                "op": "subscribe",
                "args": [f"kline.{self.timeframe}.{self.symbol}"],
            }
            ws.send(json.dumps(subscribe_msg))

        def on_message(ws, message):
            payload = json.loads(message)

            if "topic" not in payload:
                return

            if not payload["topic"].startswith("kline"):
                return

            data = payload.get("data", [])
            if not data:
                return

            k = data[0]

            bar = {
                "timestamp": int(k["start"]),
                "open": float(k["open"]),
                "high": float(k["high"]),
                "low": float(k["low"]),
                "close": float(k["close"]),
                "volume": float(k["volume"]),
            }

            with self._lock:
                self._bars.append(bar)

        def on_error(ws, error):
            pass

        def on_close(ws, *args):
            pass

        self._ws = websocket.WebSocketApp(
            url,
            on_open=on_open,
            on_message=on_message,
            on_error=on_error,
            on_close=on_close,
        )

        while self._running:
            try:
                self._ws.run_forever(
                    ping_interval=20,
                    ping_timeout=10,
                )
            except Exception:
                time.sleep(2)

    # --------------------------------------------------
    # PUBLIC SNAPSHOT (ENGINE CONSUMES THIS)
    # --------------------------------------------------
    def get_dataframe(self) -> pd.DataFrame:
        with self._lock:
            if not self._bars:
                return pd.DataFrame(
                    columns=[
                        "timestamp",
                        "open",
                        "high",
                        "low",
                        "close",
                        "volume",
                        "EMA_FAST",
                        "EMA_SLOW",
                    ]
                )

            df = pd.DataFrame(list(self._bars))

        # 🛑 REQUIRED PATCH
        df.set_index("timestamp", inplace=True)

        df["EMA_FAST"] = df["close"].ewm(
            span=20,
            adjust=False,
        ).mean()

        df["EMA_SLOW"] = df["close"].ewm(
            span=50,
            adjust=False,
        ).mean()

        return df

    # --------------------------------------------------
    # CANDLE ROUTER COMPATIBILITY
    # --------------------------------------------------
    def get_candles(self, symbol, timeframe, limit):
        df = self.get_dataframe()

        if df is None or df.empty:
            return []

        df = df.tail(limit).copy()

        return df.reset_index().to_dict("records")

    # --------------------------------------------------
    # LIVENESS CHECK
    # --------------------------------------------------
    def is_alive(self) -> bool:
        return (
            self._running
            and self._thread is not None
            and self._thread.is_alive()
            and len(self._bars) > 0
        )
