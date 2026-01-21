# execution/risk_aggregator.py


class RiskAggregator:
    # --------------------------------------------------
    # GLOBAL RISK LIMITS
    # --------------------------------------------------
    MAX_TOTAL_ALLOCATION = 0.05
    MAX_TRADES = 2

    # --------------------------------------------------
    # PHASE-84 — CORRELATED SYMBOL GROUPS
    # --------------------------------------------------
    CORRELATED_GROUPS = [
        {"BTCUSDT", "ETHUSDT"},
    ]

    @classmethod
    def evaluate(cls, decisions: list[dict]) -> list[dict]:
        # --------------------------------------------------
        # FILTER APPROVED TRADES
        # --------------------------------------------------
        approved = [d for d in decisions if d.get("approved")]

        # --------------------------------------------------
        # ENFORCE MAX TRADES (HIGHEST TRUST FIRST)
        # --------------------------------------------------
        approved = sorted(
            approved,
            key=lambda d: d.get("trust", 0),
            reverse=True
        )[:cls.MAX_TRADES]

        # --------------------------------------------------
        # PHASE-84 — CORRELATION THROTTLING
        # --------------------------------------------------
        final: list[dict] = []

        for d in approved:
            blocked = False

            for group in cls.CORRELATED_GROUPS:
                if d.get("symbol") in group:
                    for f in final:
                        if (
                            f.get("symbol") in group
                            and f.get("signal") == d.get("signal")
                        ):
                            blocked = True
                            break
                if blocked:
                    break

            if not blocked:
                final.append(d)
            else:
                d["blocked_reason"] = "CORRELATED_EXPOSURE"

        # --------------------------------------------------
        # TOTAL ALLOCATION SCALING
        # --------------------------------------------------
        total_alloc = sum(d.get("allocation", 0) for d in final)

        if total_alloc > cls.MAX_TOTAL_ALLOCATION and total_alloc > 0:
            scale = cls.MAX_TOTAL_ALLOCATION / total_alloc
            for d in final:
                d["allocation"] = round(d["allocation"] * scale, 4)
                d["risk_scaled"] = True

        return final
