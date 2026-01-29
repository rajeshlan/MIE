# telemetry/symbol_timer.py
from time import perf_counter


class SymbolTimer:
    """
    PHASE-129 — Per-symbol timing probe
    """

    def __init__(self, warn_ms: int = 800):
        self.warn_ms = warn_ms

    def start(self):
        return perf_counter()

    def stop(self, *, symbol: str, start_ts: float) -> float:
        elapsed_ms = (perf_counter() - start_ts) * 1000

        if elapsed_ms >= self.warn_ms:
            print(
                f"⚠️ SLOW SYMBOL | {symbol} | {elapsed_ms:.1f} ms"
            )

        return elapsed_ms
