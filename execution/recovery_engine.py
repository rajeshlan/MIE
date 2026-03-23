# execution/recovery_engine.py

class RecoveryEngine:
    """
    Phase-115 — RECOVERY ENGINE
    
    A specialized gatekeeper that activates during drawdowns.
    Enforces higher quality standards (Confidence, RR, Trust) 
    to prevent equity curve decay during losing streaks.
    """
    
    MAX_RECOVERY_ALLOCATION = 0.25
    MIN_TRUST = 0.6
    MIN_CONFIDENCE = 0.65
    MIN_RR = 2.0

    @staticmethod
    def allow_trade(decision, trust, expectancy, equity_curve):
        """
        Gatekeeper for recovery-mode trading.
        """
        if not equity_curve:
            return False

        dd = equity_curve.get("current_drawdown", 0)
        max_dd = equity_curve.get("max_drawdown", 0.1)

        # --------------------------------------------------
        # 1. Recovery Zone Check
        # --------------------------------------------------
        # Logic: Only apply recovery rules if we are actually in a drawdown.
        if dd < max_dd:
            return False

        # --------------------------------------------------
        # 2. Hard Quality Floors
        # --------------------------------------------------
        trust_ok = trust >= RecoveryEngine.MIN_TRUST
        conf_ok = decision.get("confidence", 0) >= RecoveryEngine.MIN_CONFIDENCE
        rr_ok = decision.get("rr", 0) >= RecoveryEngine.MIN_RR

        decision_allowed = trust_ok and conf_ok and rr_ok

        # --------------------------------------------------
        # 🧠 RECOVERY LOGGING
        # --------------------------------------------------
        print(
            f"🧠 RECOVERY FILTER | "
            f"symbol={decision.get('symbol')} | "
            f"dd={dd:.4f} | "
            f"trust={trust:.2f} ({'PASS' if trust_ok else 'FAIL'}) | "
            f"conf={decision.get('confidence'):.2f} ({'PASS' if conf_ok else 'FAIL'}) | "
            f"rr={decision.get('rr'):.1f} ({'PASS' if rr_ok else 'FAIL'}) | "
            f"ALLOWED={decision_allowed}"
        )

        return decision_allowed
