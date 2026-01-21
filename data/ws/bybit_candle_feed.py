# data/ws/bybit_candle_feed.py

import json
import threading
import time
from collections import defaultdict, deque

import websocket


class BybitCandleFeed:
    """
    Centralized WebSocket candle feed (kline).
    Shadow-only. No execution.
    """

    WS_URL = "wss://stream.bybit.com/v5/public/linear"

    def __init__(self, symbols: list[tuple[str, str]]):
        """
        symbols: [("BTCUSDT", "5m"), ...]
        """
        self.symbols = symbols
        self._candles = defaultdict(lambda: deque(maxlen=500))
        self._connected = False
        self._ws = None
        self._thread = None

        # 🔒 LIVENESS TRACKING
        self._last_message_ts = 0

    # --------------------------------------------------
    # PUBLIC API
    # --------------------------------------------------
    def start(self):
        if self._thread:
            return

        self._thread = threading.Thread(
            target=self._run,
            daemon=True,
        )
        self._thread.start()

    def get_candles(self, symbol: str, timeframe: str, limit: int = 200):
        key = (symbol, timeframe)
        data = list(self._candles.get(key, []))
        return data[-limit:]

    def is_alive(self):
        return time.time() - self._last_message_ts < 30

    # --------------------------------------------------
    # INTERNALS
    # --------------------------------------------------
    def _run(self):
        while True:
            try:
                self._connect()
            except Exception:
                time.sleep(5)

    def _connect(self):
        self._ws = websocket.WebSocketApp(
            self.WS_URL,
            on_open=self._on_open,
            on_message=self._on_message,
            on_close=self._on_close,
            on_error=self._on_error,
        )
        self._ws.run_forever(
            ping_interval=20,
            ping_timeout=10,
        )

    def _on_open(self, ws):
        self._connected = True

        args = []
        for symbol, tf in self.symbols:
            args.append(f"kline.{tf}.{symbol}")

        ws.send(json.dumps({
            "op": "subscribe",
            "args": args,
        }))

    def _on_message(self, ws, message):
        msg = json.loads(message)

        if "topic" not in msg or "data" not in msg:
            return

        topic = msg["topic"]  # kline.5m.BTCUSDT
        _, tf, symbol = topic.split(".")

        for candle in msg["data"]:
            if not candle.get("confirm"):
                continue

            key = (symbol, tf)
            self._candles[key].append({
                "timestamp": int(candle["start"]),
                "open": float(candle["open"]),
                "high": float(candle["high"]),
                "low": float(candle["low"]),
                "close": float(candle["close"]),
                "volume": float(candle["volume"]),
            })

            # 🔒 UPDATE LIVENESS TIMESTAMP (CRITICAL)
            self._last_message_ts = time.time()

    def _on_close(self, ws, *args):
        self._connected = False

    def _on_error(self, ws, error):
        self._connected = False
