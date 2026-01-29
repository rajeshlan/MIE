import time
import signal


class LiveExecutionLoop:
    """
    Controlled live execution loop for the Market Intelligence Engine.
    """

    # ============================================
    # GLOBAL SCAN INTERVAL (ADAPTIVE)
    # ============================================
    interval_seconds = 60  # default
    adaptive_interval = None

    def __init__(self, run_once_fn, interval_seconds=60, name="LIVE_LOOP"):
        self.run_once_fn = run_once_fn
        self.name = name
        LiveExecutionLoop.interval_seconds = interval_seconds
        self._running = True

        signal.signal(signal.SIGINT, self._shutdown)
        signal.signal(signal.SIGTERM, self._shutdown)

    # ============================================
    # 🔁 MAIN LOOP
    # ============================================
    def start(self):
        print(f"🚀 {self.name} started | interval={self.interval_seconds}s")

        while self._running:
            start = time.time()

            print(f"\n⏱️ Scan started @ {time.strftime('%Y-%m-%dT%H:%M:%S')}")
            self.run_once_fn()

            elapsed = time.time() - start

            sleep_seconds = (
                LiveExecutionLoop.adaptive_interval
                if LiveExecutionLoop.adaptive_interval is not None
                else LiveExecutionLoop.interval_seconds
            )

            sleep_seconds = max(0, sleep_seconds - elapsed)
            print(f"✅ Scan finished | sleep={round(sleep_seconds, 1)}s")

            time.sleep(sleep_seconds)

        print(f"\n🧠 {self.name} stopped gracefully")

    # ============================================
    # 🧠 ADAPTIVE INTERVAL CONTROL (CLASS METHOD)
    # ============================================
    @classmethod
    def set_interval(cls, seconds: int):
        cls.adaptive_interval = seconds

    # ============================================
    # SHUTDOWN
    # ============================================
    def _shutdown(self, *_):
        print(f"\n🛑 {self.name} | Shutdown signal received")
        self._running = False
