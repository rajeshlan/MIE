# execution/paper_ttl_engine.py

from datetime import datetime, timedelta


class PaperTTLEngine:
    """
    PHASE-107 — Time-based TTL exit for paper trades
    """

    @staticmethod
    def expired(trade: dict) -> bool:
        opened_at = trade.get("opened_at")
        max_minutes = trade.get("max_hold_minutes")

        if not opened_at or not max_minutes:
            return False  # no TTL configured

        opened_dt = datetime.fromisoformat(opened_at)
        expiry_time = opened_dt + timedelta(minutes=max_minutes)

        return datetime.utcnow() >= expiry_time
