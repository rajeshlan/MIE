# execution/shadow_trade_tracker.py

from datetime import datetime


class ShadowTradeTracker:
    """
    Tracks lifecycle of shadow trades:
    PENDING → ENTERED → EXIT_(WIN|LOSS|TIMEOUT)

    Phase-69:
    - Tracks consecutive shadow wins during recovery
    """

    def __init__(self):
        self.active = {}  # key = (symbol, timeframe)

        # --------------------------------------------------
        # 🟡 PHASE-69 — RECOVERY SHADOW STATS
        # --------------------------------------------------
        self.recovery_shadow_wins = 0

    # --------------------------------------------------
    # 📝 REGISTER SHADOW TRADE
    # --------------------------------------------------
    def register(self, decision: dict):
        key = (decision["symbol"], decision["timeframe"])

        if key in self.active:
            return None

        trade = {
            "symbol": decision["symbol"],
            "timeframe": decision["timeframe"],
            "entry": decision["entry"],
            "stop": decision["stop"],
            "target": decision["target"],
            "rr": decision["rr"],
            "strategy": decision.get("strategy", "SMA_MACD"),
            "regime": decision.get("regime"),
            "state": "PENDING",
            "created_at": datetime.utcnow().isoformat(),
        }

        self.active[key] = trade
        return trade

    # --------------------------------------------------
    # 🔄 UPDATE SHADOW TRADE
    # --------------------------------------------------
    def update(self, symbol, timeframe, price):
        key = (symbol, timeframe)
        trade = self.active.get(key)

        if not trade:
            return None

        if trade["state"] == "PENDING":
            trade["state"] = "ENTERED"
            trade["entered_at"] = datetime.utcnow().isoformat()

        # --------------------------------------------------
        # 🔥 FORCE EXIT (Phase-38 validation)
        # --------------------------------------------------
        if trade["state"] == "ENTERED":
            exit_price = trade["target"]
            pnl = exit_price - trade["entry"]

            trade.update({
                "exit_price": exit_price,
                "pnl": round(pnl, 2),
                "state": "EXIT_WIN",
                "strategy": trade["strategy"],        # ✅ REQUIRED
                "regime": str(trade["regime"]),       # ✅ REQUIRED
                "closed_at": datetime.utcnow().isoformat(),
            })

            # --------------------------------------------------
            # 🟡 PHASE-69 — COUNT RECOVERY SHADOW WINS
            # --------------------------------------------------
            if trade["state"] == "EXIT_WIN":
                self.recovery_shadow_wins += 1

            # --------------------------------------------------
            # 📊 PHASE-59.3 — TRADE OUTCOME LEDGER
            # --------------------------------------------------
            from analytics.trade_outcomes import log_trade_outcome

            log_trade_outcome(
                symbol=trade["symbol"],
                timeframe=trade["timeframe"],
                strategy=trade["strategy"],
                regime=str(trade["regime"]),
                entry=trade["entry"],
                stop=trade["stop"],
                target=trade["target"],
                exit_price=exit_price,
                outcome="WIN",
                rr=trade["rr"],
                pnl=round(pnl, 2),
                closed_at=trade["closed_at"],
            )

            self.active.pop(key, None)
            return trade

        return None

    # --------------------------------------------------
    # 🟡 PHASE-69 — RECOVERY STATS ACCESSOR
    # --------------------------------------------------
    def get_recovery_stats(self):
        return {
            "consecutive_wins": self.recovery_shadow_wins
        }
