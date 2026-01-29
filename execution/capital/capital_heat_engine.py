# execution/capital/capital_heat_engine.py

class CapitalHeatEngine:
    """
    Phase-113 — Capital Heat Controller

    Heat is an abstract risk unit (not money).
    Total heat across all trades must stay <= MAX_HEAT.
    """

    MAX_HEAT = 1.0

    @staticmethod
    def compute_trade_heat(intent, atr: float) -> float:
        """
        Computes how much heat this trade would consume.
        """
        risk_distance = abs(intent.entry - intent.stop)
        if atr <= 0:
            atr = risk_distance  # safe fallback

        heat = risk_distance / atr
        return round(float(heat), 4)

    @staticmethod
    def available_heat(current_heat: float) -> float:
        return max(0.0, CapitalHeatEngine.MAX_HEAT - current_heat)

    @staticmethod
    def scale_factor(required_heat: float, available_heat: float) -> float:
        if available_heat <= 0:
            return 0.0
        return round(min(1.0, available_heat / required_heat), 4)
