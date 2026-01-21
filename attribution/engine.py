# attribution/engine.py

# --------------------------------------------------
# 🧠 PHASE-21 — EXPECTANCY & TRUST SCORING
# --------------------------------------------------

MIN_TRADES_FOR_CONFIDENCE = 20


class SetupAttributionEngine:
    """
    Phase-21 Attribution Engine (READ-ONLY Intelligence)

    Converts historical outcomes into:
    - Win rate
    - Expectancy
    - Sample-weighted trust score

    🚫 No gating
    🚫 No blocking
    🚫 No sizing impact
    """

    def __init__(self, store):
        """
        store must support:
        - update(setup_id, {pnl, rr})
        - get(setup_id) -> {
            trades, wins, losses, total_pnl, avg_rr
          }
        """
        self.store = store

    # --------------------------------------------------
    # 🧠 RECORD TRADE OUTCOME (WRITE-ONLY)
    # --------------------------------------------------
    def record_trade(self, decision: dict, trade_result: dict):
        """
        trade_result example:
        {
            "pnl": float,
            "rr": float
        }
        """

        setup_id = (
            decision.get("strategy"),
            decision.get("setup_grade"),
            decision.get("regime"),
            decision.get("signal")
        )

        self.store.update(setup_id, {
            "pnl": trade_result.get("pnl"),
            "rr": trade_result.get("rr")
        })

    # --------------------------------------------------
    # 🧠 READ-ONLY TRUST METRICS
    # --------------------------------------------------
    def get_trust_metrics(self, setup_id):
        record = self.store.get(setup_id)

        if not record or record.get("trades", 0) == 0:
            return None

        trades = record["trades"]
        wins = record["wins"]
        avg_rr = record["avg_rr"]

        # -----------------------------
        # 📊 WIN RATE
        # -----------------------------
        win_rate = wins / trades

        # -----------------------------
        # 📊 EXPECTANCY (CANONICAL)
        # expectancy = (W * avg_rr) - (L * 1R)
        # -----------------------------
        expectancy = (win_rate * avg_rr) - ((1 - win_rate) * 1)

        # -----------------------------
        # 📊 SAMPLE CONFIDENCE
        # -----------------------------
        sample_factor = min(trades / MIN_TRADES_FOR_CONFIDENCE, 1.0)

        # -----------------------------
        # 🧠 TRUST SCORE (LOCKED)
        # -----------------------------
        trust_score = max(0.0, expectancy) * sample_factor

        return {
            "trades": trades,
            "win_rate": round(win_rate, 2),
            "expectancy": round(expectancy, 3),
            "trust_score": round(trust_score, 3)
        }

    # --------------------------------------------------
    # 🧪 OPTIONAL — DEBUG VISIBILITY ONLY
    # --------------------------------------------------
    def debug_print(self, decision: dict):
        """
        For replay learning only.
        DO NOT use for logic.
        """

        setup_id = (
            decision.get("strategy"),
            decision.get("setup_grade"),
            decision.get("regime"),
            decision.get("signal")
        )

        metrics = self.get_trust_metrics(setup_id)

        if metrics:
            print("🧠 ATTRIBUTION:", setup_id, metrics)
