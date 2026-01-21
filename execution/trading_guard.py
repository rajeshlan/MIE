# execution/trading_guard.py


class TradingGuard:
    # --------------------------------------------------
    # CORE GUARD LIMITS
    # --------------------------------------------------
    MAX_DRAWDOWN = 0.10     # 10% hard stop (all-time)
    MAX_DAILY_LOSS = 0.03  # 3% daily loss limit
    MIN_EXPECTANCY = 0.0
    MIN_TRUST = 0.3

    # --------------------------------------------------
    # PHASE-84/85 — RECOVERY EXIT CONFIDENCE
    # --------------------------------------------------
    RECOVERY_CONFIDENCE_EXIT = 0.75
    RECOVERY_MIN_SCANS = 5

    # --------------------------------------------------
    # MAIN GUARD ENTRYPOINT
    # --------------------------------------------------
    @classmethod
    def allow_trading(
        cls,
        *,
        equity_curve: dict | None,
        expectancy_summary: dict,
        trust_store,
    ):
        """
        Returns:
        - True        → normal trading
        - "RECOVERY"  → recovery mode
        - False       → full system halt
        """

        # --------------------------------------------------
        # PHASE-83/84 — CONFIDENCE-BASED RECOVERY EXIT
        # --------------------------------------------------
        if trust_store.in_recovery:
            confidence = trust_store.get_recovery_confidence()

            if confidence >= cls.RECOVERY_CONFIDENCE_EXIT:
                trust_store.exit_recovery_into_cooldown(
                    scans=cls.RECOVERY_MIN_SCANS
                )
                print(
                    f"🟢 RECOVERY EXIT → CONFIDENCE={confidence:.2f}"
                )
                return True

            print(
                f"🟡 RECOVERY MODE ACTIVE | confidence={confidence:.2f}"
            )
            return "RECOVERY"

        # --------------------------------------------------
        # PHASE-68/69 — DRAWDOWN → RECOVERY ENTRY
        # --------------------------------------------------
        if equity_curve:
            max_dd = equity_curve.get("max_drawdown", 0.0)

            if max_dd >= cls.MAX_DRAWDOWN:
                trust_store.enter_recovery()
                print("🟡 RECOVERY MODE ENTERED")
                return "RECOVERY"

            # --------------------------------------------------
            # 🚨 PHASE-89 — EMERGENCY ESCALATION
            # --------------------------------------------------
            if max_dd > 0.15:
                print("🚨 EMERGENCY LOCKDOWN")
                return False

            # --------------------------------------------------
            # 🛑 PHASE-85 — DAILY LOSS LIMIT
            # --------------------------------------------------
            daily_dd = equity_curve.get("daily_drawdown", 0.0)
            if daily_dd >= cls.MAX_DAILY_LOSS:
                print("🛑 DAILY LOSS LIMIT HIT")
                return False
        else:
            print("ℹ️ TradingGuard: equity_curve not available")

        # --------------------------------------------------
        # EXPECTANCY CHECK (GLOBAL FAILSAFE)
        # --------------------------------------------------
        global_exp = expectancy_summary.get("global_expectancy", 1.0)
        if global_exp < cls.MIN_EXPECTANCY:
            print("🛑 TRADING HALTED — NEGATIVE EXPECTANCY")
            return False

        # --------------------------------------------------
        # PHASE-69.5 — REVIVAL GATE
        # --------------------------------------------------
        if trust_store.can_revive() and global_exp >= 0:
            trust_store.revive()
            print("🟢 TRADING GUARD: REVIVAL CONDITIONS MET")
            return True

        # --------------------------------------------------
        # PHASE-70 — STRATEGY-LEVEL SANITY CHECK
        # --------------------------------------------------
        any_active = False

        for strat, regimes in trust_store.store.items():
            for regime, data in regimes.items():
                trust = data.get("trust", 0.0)
                expectancy = data.get("expectancy", 0.0)

                if expectancy is not None and expectancy < cls.MIN_EXPECTANCY:
                    trust_store.mark_killed(
                        strat, regime, "NEGATIVE_EXPECTANCY"
                    )
                    continue

                if trust < cls.MIN_TRUST:
                    trust_store.mark_killed(
                        strat, regime, "LOW_TRUST"
                    )
                    continue

                any_active = True

        if not any_active:
            print("🛑 ALL STRATEGIES DISABLED — SYSTEM HALT")
            return False

        # --------------------------------------------------
        # 🚫 PHASE-79 — HARD BLACKLIST GLOBAL STOP
        # --------------------------------------------------
        snapshot = trust_store.snapshot()
        for strat, regimes in snapshot["strategies"].items():
            for reg in regimes:
                if trust_store.get_blacklist_level(strat, reg) >= 3:
                    print(f"🛑 HARD BLACKLIST ACTIVE → {strat}::{reg}")
                    return False

        # --------------------------------------------------
        # ✅ NORMAL OPERATION
        # --------------------------------------------------
        print("🛡️ TRADING GUARD: ACTIVE")
        return True
