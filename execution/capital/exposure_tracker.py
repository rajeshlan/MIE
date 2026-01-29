# execution/capital/exposure_tracker.py

class ExposureTracker:
    """
    Tracks current portfolio exposure (paper or live).
    Stateless snapshot per scan.
    """

    # --------------------------------------------------
    # 🔥 CAPITAL HEAT (AGGREGATE)
    # --------------------------------------------------
    @staticmethod
    def current_heat(active_trades: list[dict]) -> float:
        """
        Returns total heat across all active trades.
        """
        return round(sum(t.get("heat", 0.0) for t in active_trades), 4)

    # --------------------------------------------------
    # 🔥 CAPITAL HEAT (PER SYMBOL)
    # --------------------------------------------------
    @staticmethod
    def by_symbol(active_trades: list[dict]) -> dict:
        """
        Returns heat exposure grouped by symbol.
        """
        exposure = {}
        for trade in active_trades:
            symbol = trade.get("symbol")
            exposure.setdefault(symbol, 0.0)
            exposure[symbol] += trade.get("heat", 0.0)
        return exposure

    # --------------------------------------------------
    # 📊 PORTFOLIO SNAPSHOT (ANALYTICS)
    # --------------------------------------------------
    @staticmethod
    def snapshot(active_trades: list[dict]) -> dict:
        """
        Returns high-level exposure metrics.
        """
        total_trades = len(active_trades)

        symbols = {t.get("symbol") for t in active_trades}
        regimes = [t.get("regime") for t in active_trades]
        volatilities = [t.get("volatility", "UNKNOWN") for t in active_trades]

        return {
            "total_trades": total_trades,
            "symbols": symbols,
            "regime_count": {
                r: regimes.count(r) for r in set(regimes)
            },
            "high_vol_trades": volatilities.count("HIGH"),
            "total_heat": ExposureTracker.current_heat(active_trades),
            "heat_by_symbol": ExposureTracker.by_symbol(active_trades),
        }
