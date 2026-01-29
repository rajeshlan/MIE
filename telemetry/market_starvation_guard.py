from dataclasses import dataclass

@dataclass
class MarketHealth:
    total: int
    trending: int
    ranging: int
    dead: int
    starvation: bool


class MarketStarvationGuard:
    """
    Determines if market conditions are too weak to trade.
    """

    MIN_TRENDING_RATIO = 0.15   # 15%
    MIN_ACTIVE_SYMBOLS = 2

    @staticmethod
    def evaluate(health: MarketHealth) -> bool:
        if health.total == 0:
            return True

        trending_ratio = health.trending / health.total

        if health.trending < MarketStarvationGuard.MIN_ACTIVE_SYMBOLS:
            return True

        if trending_ratio < MarketStarvationGuard.MIN_TRENDING_RATIO:
            return True

        return False
