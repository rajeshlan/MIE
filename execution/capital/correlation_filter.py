# execution/capital/correlation_filter.py

from execution.capital.correlation_buckets import get_bucket

# 🔥 Per-bucket heat caps
BUCKET_LIMITS = {
    "BTC": 0.4,
    "ETH": 0.35,
    "ALT": 0.25,
}


class CorrelationFilter:
    """
    Phase-114 — Correlation-aware exposure control
    """

    @staticmethod
    def bucket_heat(active_trades: list[dict]) -> dict:
        heat = {}
        for trade in active_trades:
            bucket = get_bucket(trade["symbol"])
            heat.setdefault(bucket, 0.0)
            heat[bucket] += trade.get("heat", 0.0)
        return heat

    @staticmethod
    def allow_trade(symbol: str, trade_heat: float, active_trades: list[dict]) -> bool:
        bucket = get_bucket(symbol)
        current = CorrelationFilter.bucket_heat(active_trades).get(bucket, 0.0)
        limit = BUCKET_LIMITS.get(bucket, 0.25)

        return (current + trade_heat) <= limit
