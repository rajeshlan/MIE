import numpy as np


class CorrelationEngine:
    """
    PHASE-112.1 — SYMBOL CORRELATION ENGINE

    Computes rolling correlation between symbols
    using recent returns.
    """

    @staticmethod
    def compute_returns(price_series: list[float]) -> np.ndarray:
        prices = np.array(price_series)
        return np.diff(prices) / prices[:-1]

    @staticmethod
    def correlation(series_a: list[float], series_b: list[float]) -> float:
        if len(series_a) < 10 or len(series_b) < 10:
            return 0.0

        r1 = CorrelationEngine.compute_returns(series_a)
        r2 = CorrelationEngine.compute_returns(series_b)

        min_len = min(len(r1), len(r2))
        if min_len < 5:
            return 0.0

        corr = np.corrcoef(r1[-min_len:], r2[-min_len:])[0, 1]
        return float(corr) if not np.isnan(corr) else 0.0
