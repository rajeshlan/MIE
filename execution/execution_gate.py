# execution/execution_gate.py

class ExecutionGate:
    """
    PHASE-126 — SINGLE SOURCE OF TRUTH FOR EXECUTION ELIGIBILITY
    """

    def __init__(
        self,
        *,
        active_trades,
        symbol_cooldown,
        capital_allocator,
    ):
        self.active_trades = active_trades
        self.symbol_cooldown = symbol_cooldown
        self.capital_allocator = capital_allocator

    def allow(self, decision: dict) -> tuple[bool, str]:
        symbol = decision["symbol"]
        regime = decision.get("regime")

        # 1️⃣ Active trade guard
        if self.active_trades.exists(symbol):
            return False, "ACTIVE_TRADE_EXISTS"

        # 2️⃣ Cooldown guard
        if self.symbol_cooldown.is_blocked(symbol):
            return False, "SYMBOL_COOLDOWN"

        # 3️⃣ Capital guard
        if not self.capital_allocator.can_allocate(decision):
            return False, "CAPITAL_BLOCKED"

        return True, "ALLOWED"
