# execution/global_risk_governor.py

from collections import Counter
from datetime import datetime, timedelta


class GlobalRiskGovernor:
    """
    PHASE-111 — GLOBAL RISK GOVERNOR

    Controls portfolio-level execution risk:
    - Max concurrent trades
    - Directional exposure
    - Symbol cooldowns
    """

    # ===============================
    # 🔒 GLOBAL LIMITS (SAFE DEFAULTS)
    # ===============================
    MAX_OPEN_TRADES = 3
    MAX_LONG_TRADES = 2
    MAX_SHORT_TRADES = 2

    SYMBOL_COOLDOWN_MINUTES = 10

    # --------------------------------------------------
    @staticmethod
    def filter(*, decisions, trade_store, trust_store, mode):
        """
        Filters final_decisions BEFORE execution.
        Returns reduced list of allowed decisions.
        """

        if not decisions:
            return []

        # --------------------------------------------------
        # 🧮 CURRENT PORTFOLIO STATE
        # --------------------------------------------------
        active_trades = trade_store.get_active(mode)

        open_count = len(active_trades)

        if open_count >= GlobalRiskGovernor.MAX_OPEN_TRADES:
            print("🛑 GLOBAL RISK: Max open trades reached")
            return []

        # Directional exposure
        direction_count = Counter(t["position"] for t in active_trades)

        allowed = []

        for decision in decisions:
            side = decision.get("signal")

            position = (
                "LONG" if side in ("BUY", "LONG") else
                "SHORT" if side in ("SELL", "SHORT") else None
            )

            if not position:
                continue

            # ------------------------------------------
            # 📊 DIRECTION LIMIT CHECK
            # ------------------------------------------
            if position == "LONG" and direction_count["LONG"] >= GlobalRiskGovernor.MAX_LONG_TRADES:
                print("⛔ GLOBAL RISK: Max LONG exposure reached")
                continue

            if position == "SHORT" and direction_count["SHORT"] >= GlobalRiskGovernor.MAX_SHORT_TRADES:
                print("⛔ GLOBAL RISK: Max SHORT exposure reached")
                continue

            # ------------------------------------------
            # ⏳ SYMBOL COOLDOWN CHECK
            # ------------------------------------------
            if GlobalRiskGovernor._in_cooldown(decision, trade_store, mode):
                print(f"⏳ COOLDOWN ACTIVE — skipping {decision['symbol']}")
                continue

            allowed.append(decision)

            direction_count[position] += 1
            open_count += 1

            if open_count >= GlobalRiskGovernor.MAX_OPEN_TRADES:
                break

        return allowed

    # --------------------------------------------------
    @staticmethod
    def _in_cooldown(decision, trade_store, mode):
        """
        Prevents rapid re-entry on same symbol.
        """

        symbol = decision.get("symbol")
        last_exit = trade_store.get_last_exit(symbol, mode)

        if not last_exit:
            return False

        exited_at = last_exit.get("exited_at")
        if not exited_at:
            return False

        exited_at = datetime.fromisoformat(exited_at)
        cooldown_until = exited_at + timedelta(
            minutes=GlobalRiskGovernor.SYMBOL_COOLDOWN_MINUTES
        )

        return datetime.utcnow() < cooldown_until
