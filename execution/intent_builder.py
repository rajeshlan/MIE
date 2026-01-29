# execution/intent_builder.py

from execution.intent import ExecutionIntent


def build_execution_intent(decision: dict, mode: str):
    """
    Canonical ExecutionIntent builder.
    This is the ONLY allowed way to construct an intent.
    """

    # --------------------------------------------------
    # HARD APPROVAL GATE
    # --------------------------------------------------
    if not decision.get("approved"):
        return None

    # --------------------------------------------------
    # REQUIRED FIELDS (STRICT)
    # --------------------------------------------------
    try:
        return ExecutionIntent(
            symbol=decision["symbol"],
            timeframe=decision["timeframe"],
            side=decision["signal"],  # ✅ FIXED — side, NOT signal
            entry=decision["entry"],
            stop=decision["stop"],
            target=decision["target"],
            rr=decision["rr"],
            strategy=decision["strategy"],
            regime=decision["regime"],
            confidence=decision.get("confidence", 0.0),
            trust_score=decision.get("trust_score"),
            reason=decision.get("reason", "signal"),
            mode=mode,
        )

    except KeyError as e:
        print(f"❌ INTENT BUILD FAILED — missing field: {e}")
        return None
