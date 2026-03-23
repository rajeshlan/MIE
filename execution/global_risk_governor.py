# execution/global_risk_governor.py

from collections import Counter
from datetime import datetime, timedelta
from execution.state.capital_store import CapitalStore

# ----------------------------------------
# Better Correlation Groups (Crypto Clusters)
# ----------------------------------------
# Prevents over-exposure to highly correlated asset clusters.
# If one symbol in a group is active, others in that group are filtered out.
CORRELATED_GROUPS = [
    # Majors (Market Drivers)
    {"BTCUSDT", "ETHUSDT", "SOLUSDT"},

    # L1 / Ecosystem cluster (Platform Play)
    {"ETHUSDT", "BNBUSDT", "SOLUSDT"},

    # High Beta / Retail cluster (Legacy & Memes)
    {"XRPUSDT", "ADAUSDT", "DOGEUSDT"},
]

class GlobalRiskGovernor:
    """
    PHASE-111 — GLOBAL RISK GOVERNOR

    Controls portfolio-level execution risk:
    - Max concurrent trades (Portfolio capacity)
    - Directional exposure (Long/Short delta balance)
    - Per-symbol saturation limits
    - Sector Correlation Filtering (Clustered blocking)
    - Symbol cooldowns (Anti-overtrading & Anti-revenge)
    """

    MAX_OPEN_TRADES = 4
    MAX_LONG_TRADES = 3
    MAX_SHORT_TRADES = 3
    MAX_PER_SYMBOL = 1

    SYMBOL_COOLDOWN_MINUTES = 10
    # 🛡️ EXTENDED COOLDOWN FOR LOSSES
    LOSS_COOLDOWN_MINUTES = 30 

    # --------------------------------------------------
    @staticmethod
    def filter(*, decisions, trade_store, trust_store, mode):
        """
        Filters final_decisions BEFORE execution.
        Returns reduced list of allowed decisions based on portfolio constraints.
        """

        if not decisions:
            return []

        # ------------------------------------------
        # 💰 CAPITAL CIRCUIT BREAKERS
        # ------------------------------------------
        capital = CapitalStore.load()

        # Total Drawdown Kill Switch (Hard Protection)
        if capital.get("max_drawdown_pct", 0) >= 20:
            print("🚨 TOTAL DRAWDOWN LIMIT HIT — TRADING HALTED")
            return []

        # Consecutive Loss Check (Global Portfolio Protection)
        closed_trades = trade_store.get_closed(mode)

        if len(closed_trades) >= 3:
            last_3 = closed_trades[-3:]
            if all(t.get("pnl", 0) < 0 for t in last_3):
                print("🚨 3 CONSECUTIVE LOSSES — GLOBAL PORTFOLIO HALTED")
                return []

        # --------------------------------------------------
        # 🧮 CURRENT PORTFOLIO STATE
        # --------------------------------------------------
        active_trades = trade_store.get_active(mode)
        open_count = len(active_trades)

        if open_count >= GlobalRiskGovernor.MAX_OPEN_TRADES:
            print("🛑 GLOBAL RISK: Max open trades reached")
            return []

        # Track current distribution
        direction_count = Counter(t.get("position") for t in active_trades)
        symbol_counts = Counter(t.get("symbol") for t in active_trades)
        open_symbols = {t.get("symbol") for t in active_trades}

        allowed = []

        for decision in decisions:
            side = decision.get("signal")
            symbol = decision.get("symbol")

            position = (
                "LONG" if side in ("BUY", "LONG") else
                "SHORT" if side in ("SELL", "SHORT") else None
            )

            if not position:
                continue

            # ------------------------------------------
            # 📌 PER-SYMBOL SATURATION CHECK
            # ------------------------------------------
            if symbol_counts[symbol] >= GlobalRiskGovernor.MAX_PER_SYMBOL:
                print(f"⛔ GLOBAL RISK: Symbol limit reached for {symbol}")
                continue

            # ------------------------------------------
            # 🔗 CORRELATION FILTER (Clustered)
            # ------------------------------------------
            correlation_blocked = False
            for group in CORRELATED_GROUPS:
                if symbol in group:
                    # Check if any open trade belongs to the same correlation cluster
                    if any(open_sym in group for open_sym in open_symbols):
                        print(f"⛔ CORRELATION BLOCK: Cluster {group} active. Entry denied for {symbol}")
                        correlation_blocked = True
                        break
            
            if correlation_blocked:
                continue

            # ------------------------------------------
            # 📊 DIRECTION LIMIT CHECK
            # ------------------------------------------
            if (
                position == "LONG"
                and direction_count["LONG"] >= GlobalRiskGovernor.MAX_LONG_TRADES
            ):
                print(f"⛔ GLOBAL RISK: Max LONG exposure reached (Skipping {symbol})")
                continue

            if (
                position == "SHORT"
                and direction_count["SHORT"] >= GlobalRiskGovernor.MAX_SHORT_TRADES
            ):
                print(f"⛔ GLOBAL RISK: Max SHORT exposure reached (Skipping {symbol})")
                continue

            # ------------------------------------------
            # ⏳ SYMBOL COOLDOWN CHECK (Including Loss Filter)
            # ------------------------------------------
            is_cooling, reason = GlobalRiskGovernor._check_cooldown(symbol, trade_store, mode)
            if is_cooling:
                print(f"⏳ {reason} — skipping {symbol}")
                continue

            # ------------------------------------------
            # ✅ APPROVAL
            # ------------------------------------------
            allowed.append(decision)

            # Update local counters to prevent over-filling in a single batch loop
            direction_count[position] += 1
            symbol_counts[symbol] += 1
            open_symbols.add(symbol)
            open_count += 1

            if open_count >= GlobalRiskGovernor.MAX_OPEN_TRADES:
                print("🏁 GLOBAL RISK: Max portfolio capacity reached in current batch")
                break

        return allowed

    # --------------------------------------------------
    @staticmethod
    def _check_cooldown(symbol, trade_store, mode):
        """
        Calculates if a symbol is in cooldown.
        🔥 FEATURE: Differentiates between regular cooldown and loss-based cooldown.
        """
        last_exit = trade_store.get_last_exit(symbol, mode)

        if not last_exit:
            return False, ""

        exited_at_str = last_exit.get("exited_at")
        if not exited_at_str:
            return False, ""

        try:
            exited_at = datetime.fromisoformat(exited_at_str)
        except ValueError:
            return False, ""

        # Check if the last trade was a loss
        is_loss = last_exit.get("pnl", 0) < 0
        cooldown_duration = (
            GlobalRiskGovernor.LOSS_COOLDOWN_MINUTES if is_loss 
            else GlobalRiskGovernor.SYMBOL_COOLDOWN_MINUTES
        )

        cooldown_until = exited_at + timedelta(minutes=cooldown_duration)
        
        if datetime.utcnow() < cooldown_until:
            label = "LOSS COOLDOWN" if is_loss else "RE-ENTRY COOLDOWN"
            return True, label

        return False, ""
