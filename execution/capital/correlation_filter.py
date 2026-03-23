# execution/capital/correlation_filter.py

from execution.capital.correlation_buckets import get_bucket

# 🔥 Per-bucket heat caps (Max % of portfolio allocated to correlated assets)
BUCKET_LIMITS = {
    "BTC": 0.40,    # BTC ecosystem can take 40% of total risk
    "ETH": 0.35,    # ETH ecosystem can take 35%
    "ALT": 0.15,    # 🛡️ TIGHTENED: Alts capped at 15% to prevent "shitcoin" blowup
}


class CorrelationFilter:
    """
    Phase-114 — Correlation-aware exposure control
    
    Ensures the portfolio doesn't over-index into a single asset 
    cluster and maintains directional balance to prevent stacking risk.
    """

    @staticmethod
    def bucket_heat(active_trades: list[dict]) -> dict:
        """
        Calculates current risk aggregate per bucket based on 'heat' (risk %).
        """
        heat = {}
        for trade in active_trades:
            # We skip trades marked as CLOSING to allow re-entry logic to breathe
            if trade.get("status") == "CLOSING":
                continue
                
            bucket = get_bucket(trade["symbol"])
            heat.setdefault(bucket, 0.0)
            
            # 'heat' represents the % of account risked on this specific trade (e.g. 0.01 for 1%)
            heat[bucket] += trade.get("heat", 0.0)
            
        return heat

    @staticmethod
    def allow_trade(symbol: str, trade_side: str, trade_heat: float, active_trades: list[dict]) -> bool:
        """
        Decision gate: Should we allow a new trade based on:
        1. Global Directional Limits (Max 2 same-side trades)
        2. Bucket Heat Saturation (Portfolio cluster limits)
        """
        
        # --------------------------------------------------
        # 🚫 GLOBAL DIRECTIONAL LIMIT (Anti-Correlation Flush)
        # --------------------------------------------------
        # Prevents stacking 3+ Longs or 3+ Shorts across the WHOLE portfolio.
        same_direction_count = sum(
            1 for t in active_trades 
            if t.get("side") == trade_side and t.get("status") != "CLOSING"
        )

        if same_direction_count >= 2:
            print(
                f"🚫 GLOBAL DIRECTION LIMIT | symbol={symbol} | "
                f"side={trade_side} | active_count={same_direction_count}"
            )
            return False

        # --------------------------------------------------
        # 🧠 HEAT MAP CHECK (CLUSTER LIMITS)
        # --------------------------------------------------
        bucket = get_bucket(symbol)
        current_heat_map = CorrelationFilter.bucket_heat(active_trades)
        current_bucket_heat = current_heat_map.get(bucket, 0.0)
        
        # Default to the tightened 0.15 limit if bucket is not explicitly defined
        limit = BUCKET_LIMITS.get(bucket, 0.15)

        print(
            f"🧠 CORRELATION CHECK | symbol={symbol} | "
            f"bucket={bucket} | "
            f"current_bucket_heat={current_bucket_heat:.4f} | "
            f"new_trade_heat={trade_heat:.4f} | "
            f"limit={limit:.2f}"
        )

        # Check if adding this trade exceeds the safety ceiling for this cluster
        is_allowed = (current_bucket_heat + trade_heat) <= limit

        if not is_allowed:
            print(
                f"⚠️ BUCKET LIMIT REJECTED: {symbol} exceeds {bucket} "
                f"cluster limit of {limit} (Current heat: {current_bucket_heat:.4f})"
            )

        return is_allowed
