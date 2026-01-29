class CapitalAllocator:
    """
    Determines size multiplier for a trade
    based on exposure + signal context.
    """

    MAX_TRADES = 3
    MAX_HIGH_VOL = 1

    @staticmethod
    def compute_size(
        *,
        symbol: str,
        decision: dict,
        exposure: dict,
    ) -> float:
        """
        Returns size multiplier between 0.1 and 1.0
        """

        size = 1.0

        # -----------------------------
        # Portfolio heat
        # -----------------------------
        if exposure["total_trades"] >= CapitalAllocator.MAX_TRADES:
            size *= 0.5

        # -----------------------------
        # High volatility penalty
        # -----------------------------
        if decision.get("volatility") == "HIGH":
            if exposure["high_vol_trades"] >= CapitalAllocator.MAX_HIGH_VOL:
                size *= 0.3

        # -----------------------------
        # Correlation hint (soft)
        # -----------------------------
        if symbol in exposure["symbols"]:
            size *= 0.4

        # -----------------------------
        # Absolute floor
        # -----------------------------
        return max(round(size, 2), 0.1)
