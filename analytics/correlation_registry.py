class CorrelationRegistry:
    """
    Tracks correlation clusters and active exposure.
    """

    CORRELATION_THRESHOLD = 0.75  # configurable later

    def __init__(self):
        self.clusters: dict[str, set[str]] = {}

    def register_cluster(self, symbol: str, correlated_symbols: list[str]):
        cluster = set([symbol] + correlated_symbols)

        for s in cluster:
            self.clusters[s] = cluster

    def get_cluster(self, symbol: str) -> set[str]:
        return self.clusters.get(symbol, {symbol})

    def is_cluster_exposed(self, symbol: str, active_symbols: set[str]) -> bool:
        cluster = self.get_cluster(symbol)
        return any(s in active_symbols for s in cluster)
