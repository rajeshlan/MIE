from collections import defaultdict
from datetime import datetime, timedelta
from typing import Optional

# --------------------------------------------------
# REGIME-SPECIFIC COOLDOWNS
# --------------------------------------------------
REGIME_COOLDOWNS = {
    "DEAD": timedelta(minutes=15),
    "RANGING": timedelta(minutes=7),
    "TRENDING": timedelta(minutes=3),
}


class SymbolCooldownStore:
    """
    Phase-126 — Regime-aware symbol cooldown

    Applies cooldown per (symbol + regime) pair.
    Prevents over-trading the same market condition
    while allowing regime transitions to reset eligibility.
    """

    def __init__(self, default_minutes: int = 7):
        self.default_cooldown = timedelta(minutes=default_minutes)
        self.last_action = defaultdict(lambda: None)

    # --------------------------------------------------
    # INTERNAL
    # --------------------------------------------------
    def _key(self, symbol: str, regime: Optional[str]) -> str:
        """
        Cooldown key per symbol + regime.
        """
        return f"{symbol}:{regime.upper()}" if regime else symbol

    def _cooldown_for(self, regime: Optional[str]) -> timedelta:
        if not regime:
            return self.default_cooldown
        return REGIME_COOLDOWNS.get(regime.upper(), self.default_cooldown)

    # --------------------------------------------------
    # PUBLIC API
    # --------------------------------------------------
    def mark(self, symbol: str, regime: Optional[str] = None):
        """
        Mark cooldown after execution or exit.
        """
        key = self._key(symbol, regime)
        self.last_action[key] = datetime.utcnow()

    def is_blocked(self, symbol: str, regime: Optional[str] = None) -> bool:
        """
        Check whether trading this symbol + regime is blocked.
        """
        key = self._key(symbol, regime)
        last = self.last_action.get(key)

        if not last:
            return False

        cooldown = self._cooldown_for(regime)
        return datetime.utcnow() - last < cooldown
