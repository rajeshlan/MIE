# universe/symbol_universe.py
# ⚠️ DEPRECATED: Use ranking.symbol_universe.SymbolUniverse (provider-based) instead.
# This static variant is kept for backward compatibility only.

from typing import List, Tuple, Optional
import logging

logger = logging.getLogger("MIE")

class SymbolUniverse:
    """
    PHASE-110.2 — STATIC SYMBOL UNIVERSE

    Responsibility:
    - Decide which symbols enter the scan pipeline.
    - 🛡️ PRICE FILTER: Removes high-price assets (e.g., BTC) for small account compatibility.
    - 🚀 EXPANDED UNIVERSE: Covers Majors, L1s, L2s, and High-Beta Alts.
    """

    def __init__(
        self,
        *,
        symbols: Optional[List[str]] = None,
        timeframe: str = "5m",
        max_price_threshold: float = 10000.0  # 🎯 Skip assets > $10,000 (e.g., BTC)
    ):
        # 🔥 STEP 6 — GLOBAL SYMBOL EXPANSION
        self.symbols = symbols or [
            "BTCUSDT", "ETHUSDT",             # Majors
            "SOLUSDT", "XRPUSDT", "ADAUSDT",  # Tier 1 Alts
            "DOGEUSDT",                       # Meme / High Vol
            "LINKUSDT", "AVAXUSDT",           # Infrastructure
            "MATICUSDT", "OPUSDT", "ARBUSDT", # L2 Scaling
            "INJUSDT"                         # High-Beta / DeFi
        ]
        
        self.timeframe = timeframe
        self.max_price_threshold = max_price_threshold

    def get_filtered_symbols(self, price_provider=None) -> List[Tuple[str, str]]:
        """
        Returns list of (symbol, timeframe) excluding assets that are too expensive.
        
        Args:
            price_provider: A dict or object providing current prices (symbol: price).
                           If None, it returns the full expanded list.
        """
        if not price_provider:
            return [(symbol, self.timeframe) for symbol in self.symbols]

        filtered = []
        for symbol in self.symbols:
            # Get current price from provider (Mocked or Real)
            price = price_provider.get(symbol, 0)

            # 🛡️ PRICE GUARD
            # Even if BTC is in the list, it will be skipped here if price > 10,000
            if price > self.max_price_threshold:
                logger.info(f"🚫 UNIVERSE SKIP | {symbol} is too expensive (${price}).")
                continue

            filtered.append((symbol, self.timeframe))
            
        return filtered

    def get_symbols(self) -> List[Tuple[str, str]]:
        """
        Standard getter for backward compatibility.
        """
        return [(symbol, self.timeframe) for symbol in self.symbols]

    def snapshot(self) -> dict:
        """
        Debug / logging view of the current universe.
        """
        return {
            "type": "STATIC",
            "count": len(self.symbols),
            "timeframe": self.timeframe,
            "symbols": self.symbols,
            "max_price_threshold": self.max_price_threshold
        }