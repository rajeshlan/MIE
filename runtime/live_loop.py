import time
import signal


class LiveExecutionLoop:
    """
    Controlled live execution loop for the Market Intelligence Engine.
    Handles:
    - Graceful shutdown
    - Adaptive scan interval
    - One-time WebSocket warmup (for LIVE mode)
    """

    interval_seconds = 60
    adaptive_interval = None

    def __init__(
        self,
        run_once_fn,
        interval_seconds=60,
        name="LIVE_LOOP",
        data_provider=None,
        symbols=None,
        is_live=False,
    ):
        self.run_once_fn = run_once_fn
        self.name = name
        self.data_provider = data_provider
        self.symbols = symbols or []
        self.is_live = is_live

        LiveExecutionLoop.interval_seconds = interval_seconds
        self._running = True

        signal.signal(signal.SIGINT, self._shutdown)
        signal.signal(signal.SIGTERM, self._shutdown)

    # ============================================
    # WEBSOCKET WARMUP (RUNS ONCE)
    # ============================================
    def _warmup_ws(self):
        if not self.is_live or not self.data_provider:
            return

        ready = False

        for _ in range(30):
            total_ready = 0

            for sym, tf in self.symbols:
                candles = self.data_provider.ws_feed.get_candles(sym, tf)
                if candles and len(candles) >= 5:
                    total_ready += 1

            if total_ready >= len(self.symbols):
                ready = True
                break

            time.sleep(1)

        if not ready:
            print(f"{self.name} | WS warmup incomplete — continuing")

    # ============================================
    # MAIN LOOP
    # ============================================
    def start(self):
        print(f"{self.name} started | interval={self.interval_seconds}s")

        self._warmup_ws()

        while self._running:
            start = time.time()

            try:
                self.run_once_fn()
            except Exception as e:
                print(f"{self.name} error: {e}")

            elapsed = time.time() - start

            sleep_seconds = (
                LiveExecutionLoop.adaptive_interval
                if LiveExecutionLoop.adaptive_interval is not None
                else LiveExecutionLoop.interval_seconds
            )

            sleep_seconds = max(0, sleep_seconds - elapsed)
            time.sleep(sleep_seconds)

        print(f"{self.name} stopped gracefully")

    # ============================================
    # ADAPTIVE INTERVAL CONTROL
    # ============================================
    @classmethod
    def set_interval(cls, seconds: int):
        cls.adaptive_interval = seconds

    # ============================================
    # SHUTDOWN
    # ============================================
    def _shutdown(self, *_):
        self._running = False
