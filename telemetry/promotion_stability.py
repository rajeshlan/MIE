# telemetry/promotion_stability.py

from dataclasses import dataclass


@dataclass
class PromotionStabilityResult:
    allowed: bool
    reason: str


class PromotionStabilityValidator:
    """
    PHASE-169
    Ensures system stability during promotion freeze window.
    NO mutation. NO promotion.
    """

    MAX_DRAWDOWN = 0.08  # 8%
    MAX_DEAD_RATIO = 0.6

    def evaluate(
        self,
        *,
        equity_drawdown: float,
        in_recovery: bool,
        market_starvation: bool,
        dead_ratio: float,
        execution_paused: bool,
    ) -> PromotionStabilityResult:

        if execution_paused:
            return PromotionStabilityResult(
                False, "Execution paused during freeze"
            )

        if in_recovery:
            return PromotionStabilityResult(
                False, "Recovery triggered during freeze"
            )

        if market_starvation:
            return PromotionStabilityResult(
                False, "Market starvation during freeze"
            )

        if equity_drawdown > self.MAX_DRAWDOWN:
            return PromotionStabilityResult(
                False, f"Drawdown too high ({equity_drawdown:.2%})"
            )

        if dead_ratio > self.MAX_DEAD_RATIO:
            return PromotionStabilityResult(
                False, f"Dead regime dominance ({dead_ratio:.2%})"
            )

        return PromotionStabilityResult(
            True, "System stable during freeze"
        )
