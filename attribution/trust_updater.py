# attribution/trust_updater.py

from attribution.trust_store import StrategyRegimeTrustStore

# Singleton trust store (lazy-loaded)
_TRUST_STORE = None


def _get_store(mode: str):
    global _TRUST_STORE
    if _TRUST_STORE is None:
        _TRUST_STORE = StrategyRegimeTrustStore.load(mode)
    return _TRUST_STORE


def update_trust_from_shadow(outcome: dict, *, mode: str):
    """
    Update trust store using shadow trade outcome.
    """

    store = _get_store(mode)

    strategy = outcome.get("strategy")
    regime = outcome.get("regime")

    if not strategy or not regime:
        return

    # -----------------------------------------
    # Shadow WIN → positive reinforcement
    # -----------------------------------------
    if outcome.get("outcome") == "WIN":
        current = store.get_trust(strategy, regime) or 0.5
        new_trust = min(1.0, current + 0.02)

        store.update_trust(
            strategy=strategy,
            regime=regime,
            trust=new_trust,
            expectancy=None,
            trades=None,
            mode=mode,
        )

        # Recovery-mode tracking
        store.record_shadow_win()

    # -----------------------------------------
    # Shadow LOSS → mild decay
    # -----------------------------------------
    elif outcome.get("outcome") == "LOSS":
        current = store.get_trust(strategy, regime) or 0.5
        new_trust = max(0.0, current - 0.01)

        store.update_trust(
            strategy=strategy,
            regime=regime,
            trust=new_trust,
            expectancy=None,
            trades=None,
            mode=mode,
        )
