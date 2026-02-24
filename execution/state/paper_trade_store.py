# execution/state/paper_trade_store.py

import json
from pathlib import Path
from typing import List, Dict

DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)


def _file_for_mode(mode: str) -> Path:
    return DATA_DIR / f"paper_active_trades.{mode.lower()}.json"


class PaperTradeStore:
    """
    Mode-aware persistent paper trade store.
    Replay and Live are fully isolated.
    """

    # --------------------------------------------------
    # PRIVATE DISK HELPERS
    # --------------------------------------------------

    @staticmethod
    def _load_all(mode: str) -> List[Dict]:
        file = _file_for_mode(mode)

        if not file.exists():
            return []

        try:
            return json.loads(file.read_text())
        except Exception:
            return []

    @staticmethod
    def _save_all(mode: str, trades: List[Dict]):
        file = _file_for_mode(mode)
        file.write_text(json.dumps(trades, indent=2))

    # --------------------------------------------------
    # PUBLIC API
    # --------------------------------------------------

    @staticmethod
    def load_all(mode: str) -> List[Dict]:
        return PaperTradeStore._load_all(mode)

    @staticmethod
    def add_persistent(mode: str, trade: Dict):
        trades = PaperTradeStore._load_all(mode)
        trades.append(trade)
        PaperTradeStore._save_all(mode, trades)

    @staticmethod
    def remove(mode: str, execution_id: str):
        trades = [
            t for t in PaperTradeStore._load_all(mode)
            if t.get("execution_id") != execution_id
        ]
        PaperTradeStore._save_all(mode, trades)

    @staticmethod
    def has_active(symbol: str, mode: str) -> bool:
        return any(
            t.get("symbol") == symbol and t.get("mode") == mode
            for t in PaperTradeStore._load_all(mode)
        )

    @staticmethod
    def get_active(mode: str) -> List[Dict]:
        return [
            t for t in PaperTradeStore._load_all(mode)
            if t.get("status") == "OPEN"
        ]

    @staticmethod
    def get_closed(mode: str) -> List[Dict]:
        return [
            t for t in PaperTradeStore._load_all(mode)
            if t.get("status") in ("CLOSED", "TP", "SL", "TTL")
        ]

    @staticmethod
    def count_closed(mode: str) -> int:
        return len(PaperTradeStore.get_closed(mode))
