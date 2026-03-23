# universe/symbol_universe.py
# ⚠️ DEPRECATED: Use ranking.symbol_universe.SymbolUniverse (provider-based) instead.
# This static variant is kept for backward compatibility only.

from typing import List, Tuple


class SymbolUniverse:
    """
    PHASE-110.2 — STATIC SYMBOL UNIVERSE

    Responsibility:
    - Decide which symbols enter the scan pipeline
    - NO trading logic
    - NO risk logic
    - NO execution logic
    """

    def __init__(
        self,
        *,
        symbols: List[str],
        timeframe: str,
    ):
        self.symbols = symbols
        self.timeframe = timeframe

    def get_symbols(self) -> List[Tuple[str, str]]:
        """
        Returns list of (symbol, timeframe)
        """
        return [(symbol, self.timeframe) for symbol in self.symbols]

    def snapshot(self) -> dict:
        """
        Debug / logging view
        """
        return {
            "type": "STATIC",
            "count": len(self.symbols),
            "timeframe": self.timeframe,
            "symbols": self.symbols,
        }
