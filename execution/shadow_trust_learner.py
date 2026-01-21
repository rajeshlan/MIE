# execution/shadow_trust_learner.py

from collections import defaultdict
from execution.shadow_outcome_aggregator import ShadowOutcomeAggregator


class ShadowTrustLearner:
    """
    Computes trust deltas from shadow trade outcomes.
    READ-ONLY. Does NOT modify live trust.
    """

    def __init__(self):
        self.aggregator = ShadowOutcomeAggregator()

    def compute_deltas(self):
        """
        Returns:
            dict[(strategy, regime)] -> trust_delta (float)
        """
        stats = self.aggregator.aggregate()
        deltas = {}

        for key, s in stats.items():
            count = s["count"]

            # 🚫 not enough data
            if count < 5:
                continue

            wins = s["wins"]
            losses = s["losses"]
            timeouts = s["timeouts"]

            # --------------------------------------------------
            # 🎯 CORE TRUST FORMULA (STABLE + SLOW)
            # --------------------------------------------------
            win_rate = wins / count
            loss_rate = losses / count
            timeout_rate = timeouts / count

            # Base delta
            delta = (
                (win_rate * 1.0)
                - (loss_rate * 1.2)
                - (timeout_rate * 0.5)
            )

            # Clamp
            delta = max(min(delta, 0.15), -0.15)

            deltas[key] = round(delta, 3)

        return deltas
