# performance/performance_attribution.py


def evaluate_for_blacklist(
    *,
    trust_store,
    strategy: str,
    regime: str,
    trades: int,
    winrate: float,
    pnl: float,
):
    """
    Phase-80:
    Performance-based blacklist escalation.
    NO printing.
    NO direct blocking.
    """

    MIN_TRADES = 5
    MAX_WINRATE = 0.45

    if trades < MIN_TRADES:
        return

    if winrate < MAX_WINRATE and pnl < 0:
        trust_store.escalate_blacklist(strategy, regime)
