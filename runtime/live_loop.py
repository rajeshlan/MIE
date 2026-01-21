# runtime/live_loop.py

import time
import signal
import sys
from datetime import datetime


class LiveExecutionLoop:
    """
    Controlled live execution loop for the Market Intelligence Engine.
    """

    def __init__(
        self,
        run_once_fn,
        interval_seconds: int = 60,
        name: str = "LIVE_LOOP",
    ):
        self.run_once_fn = run_once_fn
        self.interval = interval_seconds
        self.name = name
        self._running = True

        signal.signal(signal.SIGINT, self._shutdown)
        signal.signal(signal.SIGTERM, self._shutdown)

    def _shutdown(self, signum, frame):
        print(f"\n🛑 {self.name} | Shutdown signal received")
        self._running = False

    def start(self):
        print(f"\n🚀 {self.name} started | interval={self.interval}s\n")

        while self._running:
            try:
                started = datetime.utcnow()

                print(f"⏱️ Scan started @ {started.isoformat()}")

                self.run_once_fn()

                elapsed = (datetime.utcnow() - started).total_seconds()
                sleep_for = max(0, self.interval - elapsed)

                print(f"✅ Scan finished | sleep={sleep_for:.1f}s\n")
                time.sleep(sleep_for)

            except Exception as e:
                print("🔥 LIVE LOOP ERROR (non-fatal):", repr(e))
                time.sleep(self.interval)

        print(f"\n🧠 {self.name} stopped gracefully")
        sys.exit(0)
