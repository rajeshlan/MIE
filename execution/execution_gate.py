import logging

logger = logging.getLogger("MIE")

class ExecutionGate:
    """
    PHASE-126 — SINGLE SOURCE OF TRUTH FOR EXECUTION ELIGIBILITY
    FINAL EXECUTION GATE — LAST LINE OF DEFENSE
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
        self.min_confidence_threshold = 0.40

    def allow(self, intent, ctx, policy) -> tuple[bool, str]:
        """
        Combines stateful guards (active trades/cooldowns) with 
        strict intent validation.
        
        Returns:
            (allowed: bool, reason: str)
        """
        # ✅ FIX 1: Use getattr because intent is a class instance, not a dict
        symbol = getattr(intent, "symbol", "UNKNOWN")

        # --------------------------------------------------
        # 🛑 1. SYSTEM & POLICY GUARDS
        # --------------------------------------------------
        
        # REPLAY SAFETY (ABSOLUTE BLOCK for live execution logic)
        if ctx.mode == "REPLAY":
            return False, "REPLAY_MODE_BLOCKED"

        # LIVE PERMISSION CHECK (Check environment/policy settings)
        #if not getattr(policy, "allow_live_orders", False):
            #return False, "LIVE_ORDERS_DISABLED_BY_POLICY"

        # --------------------------------------------------
        # 🛑 2. STATEFUL GUARDS (The "Engine" Checks)
        # --------------------------------------------------

        # ✅ FIX 3: Corrected Active Trade guard for PaperTradeStore API
        if self.active_trades:
            active = self.active_trades.get_active(ctx.mode)
            active_symbols = {t.get("symbol") for t in active}
            
            if symbol in active_symbols:
                return False, f"ACTIVE_TRADE_EXISTS: {symbol}"

        # ✅ FIX 4: Cooldown guard with Safety Patch
        if self.symbol_cooldown and self.symbol_cooldown.is_blocked(symbol):
            return False, f"SYMBOL_COOLDOWN_ACTIVE: {symbol}"

        # --------------------------------------------------
        # 🛑 3. INTENT VALIDATION (The "Intelligence" Checks)
        # --------------------------------------------------

        # ✅ FIX 2: Confidence extraction via getattr
        confidence = getattr(intent, "confidence", 0)
        if confidence is None or confidence < self.min_confidence_threshold:
            return False, f"LOW_CONFIDENCE: {confidence:.2f} < {self.min_confidence_threshold}"

        # ✅ FIX 2: Entry validation via getattr
        entry = getattr(intent, "entry", None)
        if not entry or entry <= 0:
            return False, "MISSING_OR_INVALID_ENTRY_PRICE"

        # ✅ FIX 2: Stop / Target validation via getattr
        stop = getattr(intent, "stop", None)
        target = getattr(intent, "target", None)
        if not stop or not target:
            return False, "MISSING_SL_OR_TP_LEVELS"

        # --------------------------------------------------
        # 🛑 4. FINANCIAL & RISK GUARDS
        # --------------------------------------------------

        # ✅ FIX 2: Position size safety via getattr
        size = getattr(intent, "size", None) or getattr(intent, "qty", None)
        if size is not None and size <= 0:
            return False, "INVALID_POSITION_SIZE"

        # ✅ FIX 4: Capital guard with Safety Patch
        if self.capital_allocator and not self.capital_allocator.can_allocate(intent):
            return False, "CAPITAL_ALLOCATION_BLOCKED"

        # --------------------------------------------------
        # ✅ APPROVED
        # --------------------------------------------------
        logger.info(f"✅ EXECUTION GATE PASSED | {symbol} | Conf: {confidence:.2f}")
        return True, "APPROVED"