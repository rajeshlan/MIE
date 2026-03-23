# data/ws/bybit_candle_feed.py

import json
import threading
import time
from collections import defaultdict, deque

import websocket


class BybitCandleFeed:
    """
    Production-grade WebSocket candle feed.
    Stores ONLY confirmed candles by default.
    """

    WS_URL = "wss://stream.bybit.com/v5/public/linear"

    def __init__(self, symbols: list[tuple[str, str]]):
        self.symbols = symbols
        self._candles = defaultdict(lambda: deque(maxlen=500))

        self._connected = False
        self._ws = None
        self._thread = None
        self._running = True
        self._last_message_ts = 0

        # 🔥 PRODUCTION DEFAULT
        self.confirmed_only = True

    # =========================================================
    # PUBLIC API
    # =========================================================

    def _make_key(self, symbol: str, timeframe: str) -> str:
        return f"{symbol.upper()}_{timeframe.lower()}"

    def start(self):
        if self._thread:
            return

        self._thread = threading.Thread(
            target=self._run,
            daemon=True,
        )
        self._thread.start()

    def stop(self):
        self._running = False
        if self._ws:
            self._ws.close()

    def get_candles(self, symbol: str, timeframe: str, limit: int = 200):
        key = self._make_key(symbol, timeframe)
        data = list(self._candles.get(key, []))
        return data[-limit:]

    def is_alive(self):
        """
        True if we recently received a WS message, or the feed thread is running
        but no candle yet (warmup). Do not use this to block REST fallback in
        MarketDataProvider.fetch — that caused empty scans until first tick.
        """
        if self._last_message_ts == 0:
            return self._thread is not None and self._thread.is_alive()
        return time.time() - self._last_message_ts < 30

    # =========================================================
    # INTERNALS
    # =========================================================

    def _run(self):
        while self._running:
            try:
                self._connect()
            except Exception as e:
                print("❌ WS reconnect error:", e)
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

    # =========================================================
    # SUBSCRIBE
    # =========================================================

    def _on_open(self, ws):
        self._connected = True
        print("🟢 WS connection opened")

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

        args = []
        for symbol, tf in self.symbols:
            mapped_tf = interval_map.get(tf, tf)
            args.append(f"kline.{mapped_tf}.{symbol}")

        ws.send(json.dumps({
            "op": "subscribe",
            "args": args,
        }))

    # =========================================================
    # MESSAGE HANDLER
    # =========================================================

    def _on_message(self, ws, message):
        msg = json.loads(message)

        if "topic" not in msg or "data" not in msg:
            return

        topic = msg["topic"]
        _, tf_raw, symbol = topic.split(".")

        reverse_map = {
            "1": "1m",
            "3": "3m",
            "5": "5m",
            "15": "15m",
            "30": "30m",
            "60": "1h",
            "240": "4h",
            "D": "1d",
        }

        tf = reverse_map.get(tf_raw, tf_raw)
        key = f"{symbol.upper()}_{tf.lower()}"

        for candle in msg["data"]:

            # 🔥 Only store confirmed candles
            if self.confirmed_only and not candle.get("confirm", False):
                continue

            candle_obj = {
                "timestamp": int(candle["start"]),
                "open": float(candle["open"]),
                "high": float(candle["high"]),
                "low": float(candle["low"]),
                "close": float(candle["close"]),
                "volume": float(candle["volume"]),
            }

            bucket = self._candles[key]

            if bucket and bucket[-1]["timestamp"] == candle_obj["timestamp"]:
                bucket[-1] = candle_obj
            else:
                bucket.append(candle_obj)

            self._last_message_ts = time.time()

    # =========================================================
    # CLOSE / ERROR
    # =========================================================

    def _on_close(self, ws, *args):
        self._connected = False
        print("🔌 WS connection closed")

    def _on_error(self, ws, error):
        self._connected = False
        print(f"❌ WS error: {error}")
