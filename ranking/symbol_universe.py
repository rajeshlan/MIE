# ranking/symbol_universe.py

from datetime import datetime, timedelta
import math

class SymbolUniverse:
    """
    PHASE-110.3 — Top-Volume Symbol Universe (Paper-Safe)

    Responsibility:
    - Decide WHICH symbols to scan
    - NEVER decide entries or execution
    """

    def __init__(
        self,
        *,
        provider,
        quote="USDT",
        min_volume_usdt=5_000_000,
        top_n=20,
        timeframe="5m",
        refresh_minutes=30,
    ):
        self.provider = provider
        self.quote = quote
        self.min_volume_usdt = min_volume_usdt
        self.top_n = top_n
        self.timeframe = timeframe
        self.refresh_minutes = refresh_minutes

        self._cached = []
        self._last_refresh: datetime | None = None

    # --------------------------------------------------
    # PUBLIC API
    # --------------------------------------------------
    def get_symbols(self):
        if self._cache_valid():
            return self._cached

        symbols = self._build_universe()
        self._cached = symbols
        self._last_refresh = datetime.utcnow()
        return symbols

    # --------------------------------------------------
    # INTERNALS
    # --------------------------------------------------
    def _cache_valid(self):
        if not self._cached or not self._last_refresh:
            return False

        age = datetime.utcnow() - self._last_refresh
        return age < timedelta(minutes=self.refresh_minutes)

    def _build_universe(self):
        markets = self.provider.fetch_markets()

        eligible = []

        for m in markets:
            # ---------------- HARD FILTERS ----------------
            if not m.get("symbol"):
                continue

            if not m["symbol"].endswith(self.quote):
                continue

            if not m.get("active", True):
                continue

            if m.get("type") not in ("swap", "perpetual"):
                continue

            volume = m.get("volume_usdt", 0)
            if volume < self.min_volume_usdt:
                continue

            # ---------------- SCORE ----------------
            score = math.log(volume + 1)

            eligible.append({
                "symbol": m["symbol"],
                "score": score,
            })

        # ---------------- RANK ----------------
        eligible.sort(key=lambda x: x["score"], reverse=True)

        selected = eligible[: self.top_n]

        return [
            (item["symbol"], self.timeframe)
            for item in selected
        ]

    # --------------------------------------------------
    # DEBUG / VISIBILITY
    # --------------------------------------------------
    def snapshot(self):
        return {
            "type": "TOP_VOLUME",
            "count": len(self._cached),
            "timeframe": self.timeframe,
            "symbols": [s for s, _ in self._cached],
        }
