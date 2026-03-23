# execution/state/paper_trade_store.py

import json
import time
from pathlib import Path
from typing import List, Dict
from datetime import datetime, timezone

DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)


def _file_for_mode(mode: str) -> Path:
    return DATA_DIR / f"paper_active_trades.{mode.lower()}.json"


class PaperTradeStore:
    """
    Mode-aware persistent paper trade store.
    Handles persistence, trade filtering, symbol cooldowns, and state maintenance.
    """

    # In-memory cache for cooldown tracking (Per-Session)
    _LAST_TRADE_TS: Dict[str, float] = {}

    # --------------------------------------------------
    # 🧹 MAINTENANCE API
    # --------------------------------------------------

    @staticmethod
    def clear(mode: str):
        """
        Hard reset: Overwrites the mode-specific JSON store with an empty list.
        Useful for fresh boots or strategy resets.
        """
        file = _file_for_mode(mode)
        file.write_text("[]")
        print(f"🧹 STATE CLEANSED | Mode: {mode} | File: {file.name}")

    @staticmethod
    def clear_stale(mode: str, max_age_minutes: int = 15):
        """
        Soft reset: Removes trades older than max_age_minutes while preserving fresh ones.
        Uses timezone-aware comparison to prevent accidental wipes.
        """
        file = _file_for_mode(mode)
        if not file.exists():
            return

        try:
            trades = json.loads(file.read_text())
        except Exception:
            return

        now = datetime.now(timezone.utc)
        fresh_trades = []

        for t in trades:
            opened_at_str = t.get("opened_at")
            if not opened_at_str:
                continue

            try:
                opened_at = datetime.fromisoformat(opened_at_str)
                
                # Normalize to UTC
                if opened_at.tzinfo is None:
                    opened_at = opened_at.replace(tzinfo=timezone.utc)
                else:
                    opened_at = opened_at.astimezone(timezone.utc)

                age_mins = (now - opened_at).total_seconds() / 60

                if age_mins < max_age_minutes:
                    fresh_trades.append(t)
            except (ValueError, TypeError):
                continue

        removed_count = len(trades) - len(fresh_trades)
        if removed_count > 0:
            PaperTradeStore._save_all(mode, fresh_trades)
            print(f"♻️ PURGED {removed_count} stale trades from {mode} store.")

    # --------------------------------------------------
    # ⏱️ COOLDOWN LOGIC
    # --------------------------------------------------

    @classmethod
    def recently_traded(cls, symbol: str, cooldown_sec: int = 300) -> bool:
        """
        Checks if a symbol has been traded too recently.
        """
        now = time.time()
        last = cls._LAST_TRADE_TS.get(symbol)
        
        if last and (now - last < cooldown_sec):
            return True
            
        cls._LAST_TRADE_TS[symbol] = now
        return False

    # --------------------------------------------------
    # 💾 DISK I/O HELPERS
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
    # 📈 PUBLIC API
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
    def update_trade(mode: str, execution_id: str, updated_trade: Dict):
        trades = PaperTradeStore._load_all(mode)
        new_trades = [
            updated_trade if t.get("execution_id") == execution_id else t 
            for t in trades
        ]
        PaperTradeStore._save_all(mode, new_trades)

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
            t.get("symbol") == symbol
            and t.get("status") == "OPEN"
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