# execution/capital/signal_cluster.py

CLUSTERS = {
    "BTC": {"BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT"},
    "ALT": {"XRPUSDT", "ADAUSDT", "DOGEUSDT", "MATICUSDT"},
}


class SignalClusterGuard:
    """
    Prevents opening multiple highly correlated positions.
    """

    def __init__(self, active_trades: dict):
        """
        active_trades: {symbol -> trade}
        """
        self.active_trades = active_trades

    def _cluster_of(self, symbol: str):
        for name, members in CLUSTERS.items():
            if symbol in members:
                return name
        return None

    def allow(self, decision: dict) -> bool:
        symbol = decision.get("symbol")
        side = decision.get("side")

        cluster = self._cluster_of(symbol)
        if not cluster:
            return True

        for sym, trade in self.active_trades.items():
            if trade.get("side") != side:
                continue

            if sym in CLUSTERS.get(cluster, set()):
                return False

        return True
