# core/decision_normalizer.py

from datetime import datetime
from core.serialization import normalize_enum


def normalize_decision(raw, *, symbol: str, timeframe: str, mode: str) -> dict:
    """
    Canonical decision shape for ALL downstream systems.

    Verdicts:
    - APPROVE
    - WAIT
    - REJECT
    - EXPIRE
    """

    now = datetime.utcnow().isoformat()

    # --------------------------------------------------
    # SAFE FALLBACK (NO SIGNAL)
    # --------------------------------------------------
    if raw is None:
        return {
            "timestamp": now,
            "symbol": symbol,
            "timeframe": timeframe,
            "mode": mode,

            "verdict": "REJECT",
            "approved": False,

            "signal": None,
            "strategy": None,
            "confidence": None,
            "setup_grade": None,
            "reason": "no_signal",

            "price": None,

            # WAIT STATE
            "wait_reason": None,
            "wait_age": None,

            # EXECUTION
            "shadow": None,
            "entry": None,
            "stop": None,
            "target": None,
            "rr": None,

            # REGIME / TRUST
            "regime": None,
            "trust_score": None,
            "trust_action": "NONE",
            "trust_reason": None,
        }

    # --------------------------------------------------
    # SAFE ACCESS (dict OR object)
    # --------------------------------------------------
    if isinstance(raw, dict):
        get = raw.get
    else:
        get = lambda k, d=None: getattr(raw, k, d)

    verdict = get("verdict", "REJECT")
    if not isinstance(verdict, str):
        verdict = str(verdict)

    approved = verdict == "APPROVE"

    # --------------------------------------------------
    # CANONICAL DECISION
    # --------------------------------------------------
    decision = {
        "timestamp": get("timestamp", now),
        "symbol": symbol,
        "timeframe": timeframe,
        "mode": mode,

        # CORE VERDICT
        "verdict": verdict,
        "approved": approved,

        # SIGNAL INFO
        "signal": get("signal"),
        "strategy": get("strategy"),
        "confidence": get("confidence"),
        "setup_grade": get("setup_grade"),
        "reason": get("reason"),

        # PRICE ANCHOR
        "price": get("price"),

        # WAIT STATE (PHASE-43)
        "wait_reason": get("wait_reason"),
        "wait_age": get("wait_age"),

        # EXECUTION
        "shadow": get("shadow"),
        "entry": get("entry"),
        "stop": get("stop"),
        "target": get("target"),
        "rr": get("rr"),

        # REGIME (ENUM → STRING, JSON SAFE)
        "regime": normalize_enum(get("regime")),

        # TRUST (EXPLAINABLE)
        "trust_score": get("trust_score"),
        "trust_action": get("trust_action", "NONE"),
        "trust_reason": get("trust_reason"),
        # FLOWPULSE V2
        "flow_score": get("flow_score"),
        "flow_direction": get("flow_direction"),
        "flow_confidence": get("flow_confidence"),
        "flow_meta": get("flow_meta"),
        # ICT CONTEXT
        "ict_mss": get("ict_mss"),
        "ict_liquidity_pool": get("ict_liquidity_pool"),
        "ict_liquidity_sweep": get("ict_liquidity_sweep"),
        "ict_mtf_bias": get("ict_mtf_bias"),
        "ict_kill_zone": get("ict_kill_zone"),
        # LIFECYCLE TRACE
        "lifecycle_state": get("lifecycle_state"),
        "lifecycle_trace": get("lifecycle_trace"),
    }

    return decision
