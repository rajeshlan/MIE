import time
import requests

BYBIT_TIME_URL = "https://api.bybit.com/v5/market/time"

class TimeSync:
    _offset_ms = 0
    _last_sync = 0
    _sync_interval = 60  # seconds

    @classmethod
    def sync(cls):
        try:
            r = requests.get(BYBIT_TIME_URL, timeout=5)
            data = r.json()
            server_time = int(data["result"]["timeSecond"]) * 1000
            local_time = int(time.time() * 1000)

            cls._offset_ms = server_time - local_time
            cls._last_sync = time.time()

            print(f"⏱ TimeSync offset set: {cls._offset_ms} ms")

        except Exception as e:
            print(f"⚠ TimeSync failed: {e}")

    @classmethod
    def get_timestamp(cls):
        # auto refresh every minute
        if time.time() - cls._last_sync > cls._sync_interval:
            cls.sync()

        return int(time.time() * 1000) + cls._offset_ms
