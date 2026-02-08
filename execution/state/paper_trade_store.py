# file: execution/state/paper_trade_store.py

import json
from pathlib import Path
from typing import List, Dict

DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)

ACTIVE_FILE = DATA_DIR / "paper_active_trades.json"


class PaperTradeStore:
    """
    Persistent paper trade store + lightweight in-memory helpers.

    Disk storage remains the source of truth.
    In-memory helpers exist ONLY for fast execution-time checks.
    """

    # --------------------------------------------------
    # IN-MEMORY (EXECUTION-TIME ONLY)
    # --------------------------------------------------
    _trades: List[Dict] = []

    @classmethod
    def add(cls, fill: Dict):
        """
        Add a trade to the in-memory active set.
        Does NOT replace disk persistence.
        """
        cls._trades.append(fill)

    @classmethod
    def exists(cls, symbol: str) -> bool:
        """
        Returns True if an active trade exists for the symbol
        (in-memory execution view).
        """
        return any(t.get("symbol") == symbol for t in cls._trades)

    @classmethod
    def count(cls) -> int:
        """
        Returns number of active trades (in-memory execution view).
        """
        return len(cls._trades)

    # --------------------------------------------------
    # DISK PERSISTENCE
    # --------------------------------------------------
    @staticmethod
    def _load_all() -> List[Dict]:
        if not ACTIVE_FILE.exists():
            return []
        try:
            return json.loads(ACTIVE_FILE.read_text())
        except Exception:
            return []

    @staticmethod
    def _save_all(trades: List[Dict]):
        ACTIVE_FILE.write_text(json.dumps(trades, indent=2))

    # --------------------------------------------
    # PUBLIC API (DISK-BASED)
    # --------------------------------------------
    @staticmethod
    def get_active(mode: str) -> List[Dict]:
        return [
            t for t in PaperTradeStore._load_all()
            if t.get("mode") == mode
        ]

    @staticmethod
    def has_active(symbol: str, mode: str) -> bool:
        return any(
            t.get("symbol") == symbol and t.get("mode") == mode
            for t in PaperTradeStore._load_all()
        )

    @staticmethod
    def add_persistent(trade: Dict):
        """
        Explicit disk persistence.
        (Separated to avoid ambiguity with in-memory add)
        """
        trades = PaperTradeStore._load_all()
        trades.append(trade)
        PaperTradeStore._save_all(trades)

    @staticmethod
    def remove(execution_id: str):
        trades = [
            t for t in PaperTradeStore._load_all()
            if t.get("execution_id") != execution_id
        ]
        PaperTradeStore._save_all(trades)

    # --------------------------------------------
    # COOLDOWN / EXIT SUPPORT
    # --------------------------------------------
    @classmethod
    def get_closed(cls, mode: str) -> List[Dict]:
        """
        Returns closed paper trades for a given mode.
        (Existing API from earlier phases.)
        """
        return [
            t for t in cls._load_all()
            if t.get("mode") == mode and t.get("status") == "CLOSED"
        ]

    @staticmethod
    def get_last_exit(symbol, mode):
        """
        Returns last exit record for a symbol (if any)
        """
        exits = PaperTradeStore.get_closed(mode)

        for e in reversed(exits):
            if e.get("symbol") == symbol:
                return e

        return None

    # --------------------------------------------------
    # LEARNING / READINESS SUPPORT (Phase-142)
    # --------------------------------------------------
    @classmethod
    def count_closed(cls, mode: str) -> int:
        """
        Returns number of CLOSED paper trades for a given mode.
        Phase-142 learning readiness gate.
        """
        closed = cls.get_closed(mode)
        if not closed:
            return 0
        return len(closed)

    # --------------------------------------------------
    # GOVERNANCE / PROMOTION METRIC (Phase-194)
    # --------------------------------------------------
    @classmethod
    def closed_trades_count(cls) -> int:
        """
        READ-ONLY metric for governance / promotion logic.
        Counts how many trades have reached a terminal state.
        """
        return sum(
            1
            for trade in cls._load_all()
            if trade.get("status") in ("CLOSED", "TP", "SL", "TTL")
        )
