import time
from collections import defaultdict


class CandleHealthMonitor:
    """
    Tracks candle continuity & WS health per (symbol, timeframe)
    """

    def __init__(self, expected_interval_sec: int):
        self.expected_interval = expected_interval_sec
        self.last_ts = {}
        self.gaps = defaultdict(int)
        self.last_seen = {}

    def update(self, symbol, timeframe, timestamp_ms):
        key = (symbol, timeframe)
        ts = timestamp_ms // 1000

        now = int(time.time())
        self.last_seen[key] = now

        if key in self.last_ts:
            delta = ts - self.last_ts[key]
            if delta > self.expected_interval * 1.5:
                self.gaps[key] += 1

        self.last_ts[key] = ts

    def is_healthy(self, symbol, timeframe) -> bool:
        key = (symbol, timeframe)

        # never received candles
        if key not in self.last_seen:
            return False

        # stale feed
        if time.time() - self.last_seen[key] > self.expected_interval * 2:
            return False

        # too many gaps
        if self.gaps[key] >= 3:
            return False

        return True
