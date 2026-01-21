def process_shadow_outcome(outcome, trust_store):
    """
    Phase-80 / Phase-81
    Centralized blacklist escalation on losses.
    Redemption is handled via probation decay (trust_store.decay_probation).
    Called once per closed shadow trade.
    """

    strategy = outcome.get("strategy")
    regime = outcome.get("regime")
    pnl = outcome.get("pnl", 0.0)

    if not strategy or not regime:
        return

    # --------------------------------------------------
    # Escalate blacklist ONLY on losses
    # --------------------------------------------------
    if pnl < 0:
        trust_store.escalate_blacklist(strategy, regime)

    # --------------------------------------------------
    # Positive pnl does NOT directly modify blacklist
    # Probation redemption happens via Phase-81 decay
    # --------------------------------------------------
