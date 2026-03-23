# core/symbol_store.py

from datetime import datetime, timezone

class SymbolStore:
    """
    PHASE-103+ — SYMBOL STATE TRACKER
    
    Tracks all symbols seen by the system to prevent the 'Empty Symbols Page' bug.
    Maps internal engine state to dashboard-readable status.
    """

    def __init__(self):
        # In a production environment, this should ideally load from a 
        # small JSON file or Redis to persist across engine restarts.
        self.symbols = {}

    def update(self, symbol: str, data: dict):
        """
        Generic update for a symbol. 
        Ensures the symbol entry exists and updates specified fields.
        """
        existing = self.symbols.get(symbol, {
            "symbol": symbol,
            "status": "IDLE",
            "regime": "UNKNOWN",
            "reason": None,
            "execution_id": None
        })
        
        # Merge new data into existing record
        existing.update(data)
        existing["last_updated"] = datetime.now(timezone.utc).isoformat()
        
        self.symbols[symbol] = existing

    def mark_active(self, symbol: str, execution_id: str):
        """
        Moves symbol to ACTIVE status when a trade successfully opens.
        """
        self.update(symbol, {
            "status": "ACTIVE",
            "execution_id": execution_id,
            "reason": "Trade currently open"
        })

    def mark_skipped(self, symbol: str, reason: str):
        """
        Marks symbol as skipped (e.g. correlation limits, already active, or low confidence).
        This is what populates the 'Skipped' rows on your dashboard.
        """
        self.update(symbol, {
            "status": "SKIP",
            "reason": reason
        })

    def get_all(self) -> list:
        """
        Returns all symbols sorted by the most recently seen.
        """
        all_symbols = list(self.symbols.values())
        return sorted(all_symbols, key=lambda x: x.get("last_updated", ""), reverse=True)

    def clear(self):
        """Resets the store (use with caution)."""
        self.symbols = {}
