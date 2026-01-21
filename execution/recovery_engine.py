# execution/recovery_engine.py

class RecoveryEngine:
    MAX_RECOVERY_ALLOCATION = 0.25
    MIN_TRUST = 0.6
    MIN_CONFIDENCE = 0.65
    MIN_RR = 2.0

    @staticmethod
    def allow_trade(decision, trust, expectancy, equity_curve):
        if not equity_curve:
            return False

        dd = equity_curve.get("current_drawdown", 0)
        max_dd = equity_curve.get("max_drawdown", 0.1)

        # Must be in recovery zone
        if dd < max_dd:
            return False

        if trust < RecoveryEngine.MIN_TRUST:
            return False

        if decision.get("confidence", 0) < RecoveryEngine.MIN_CONFIDENCE:
            return False

        if decision.get("rr", 0) < RecoveryEngine.MIN_RR:
            return False

        return True
