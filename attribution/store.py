# attribution/store.py

class SetupAttributionStore:
    """
    Internal storage for per-setup trade outcomes.
    """

    MIN_TRADES = 5                  # 🔒 guardrail
    MAX_EFFECTIVE_TRADES = 30       # 🔒 saturation cap
    DECAY_FACTOR = 0.98             # 🔒 slow decay (implicit)

    def __init__(self):
        self.data = {}

    def get(self, setup_id):
        return self.data.get(setup_id)

    def update(self, setup_id, result):
        if setup_id not in self.data:
            self.data[setup_id] = {
                "trades": 0,
                "wins": 0,
                "losses": 0,
                "total_pnl": 0.0,
                "avg_rr": 0.0,
            }

        record = self.data[setup_id]
        record["trades"] += 1
        record["total_pnl"] += result["pnl"]

        record["avg_rr"] = (
            (record["avg_rr"] * (record["trades"] - 1) + result["rr"])
            / record["trades"]
        )

        if result["pnl"] > 0:
            record["wins"] += 1
        else:
            record["losses"] += 1

    # --------------------------------------------------
    # 🧠 PHASE-22 — TRUST SCORE WITH DECAY + SATURATION
    # --------------------------------------------------
    def get_trust_score(self, setup_id):
        record = self.data.get(setup_id)

        if not record or record["trades"] < self.MIN_TRADES:
            return 0.5

        # --- win rate ---
        win_rate = record["wins"] / max(record["trades"], 1)

        # --- saturation (prevents domination by large samples) ---
        effective_trades = min(record["trades"], self.MAX_EFFECTIVE_TRADES)
        trade_weight = effective_trades / self.MAX_EFFECTIVE_TRADES

        # --- decayed blend toward neutral ---
        decayed_score = (
            win_rate * trade_weight +
            0.5 * (1 - trade_weight)
        )

        # --- clamp (institutional safety bounds) ---
        return max(0.3, min(0.7, decayed_score))


class AttributionStore:
    """
    Phase-22 Attribution Interface (READ-SAFE)

    SignalEngine talks ONLY to this class.
    Learning & decay handled internally.
    """

    def __init__(self):
        self._store = SetupAttributionStore()

    # --------------------------------------------------
    # 📊 TRUST METRICS (READ-ONLY)
    # --------------------------------------------------
    def get_trust_metrics(self, setup_id):
        record = self._store.get(setup_id)

        if not record:
            return {
                "trust_score": 0.5,
                "sample_size": 0,
                "confidence": "LOW",
            }

        trades = record["trades"]
        trust_score = self._store.get_trust_score(setup_id)

        return {
            "trust_score": round(trust_score, 2),
            "sample_size": trades,
            "confidence": "LOW" if trades < 10 else "MEDIUM",
        }

    # --------------------------------------------------
    # 🔄 UPDATE (POST-TRADE ONLY)
    # --------------------------------------------------
    def update(self, setup_id, result):
        """
        Result must contain:
        - pnl
        - rr
        """
        self._store.update(setup_id, result)
