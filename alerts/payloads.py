# alerts/payloads.py

from datetime import datetime, timezone

def resolve_severity(payload: dict) -> str:
    """
    Determines the priority of the alert based on trust, 
    confidence, and available price data.
    """
    if payload.get("synthetic"):
        return "INFO"

    # If no signal/direction is provided, it's just a status update
    if payload.get("signal") is None and payload.get("position") is None:
        return "INFO"

    confidence = payload.get("confidence") or 0
    trust = payload.get("trust")

    # High-conviction trades get URGENT status
    if confidence >= 0.8 and trust is not None and trust >= 0.6:
        return "URGENT"

    # Full geometry (Entry/SL/TP) makes it an EXECUTION alert
    if payload.get("entry") and payload.get("stop") and payload.get("target"):
        return "EXECUTION"

    return "SETUP"


def build_alert_payload(intent: dict, *, mode: str) -> dict:
    """
    Constructs the canonical dictionary used by the AlertRouter.
    
    ✔ Ensures timeframe is never null
    ✔ Maps confidence and trust for severity resolution
    ✔ Standardizes timestamp format
    """
    
    payload = {
        "type": "EXECUTION_INTENT",

        # Meta
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "mode": mode,

        # Identity
        "symbol": intent.get("symbol", "UNKNOWN"),
        # ✅ FIX 1: Timeframe fallback to 5m to prevent Alert formatting crashes
        "timeframe": intent.get("timeframe") or "5m", 
        "strategy": intent.get("strategy", "N/A"),

        # Direction (Support for both signal and position keys)
        "signal": intent.get("signal"),
        "position": intent.get("position") or intent.get("side"),

        # Price geometry
        "entry": intent.get("entry"),
        "stop": intent.get("stop"),
        "target": intent.get("target"),
        "rr": intent.get("rr"),
        "leverage": intent.get("leverage", 3),

        # Context
        "confidence": intent.get("confidence"),
        "regime": intent.get("regime"),
        "trust": intent.get("trust_score") or intent.get("trust"),

        # Flags
        "synthetic": bool(intent.get("synthetic", False)),
    }

    # Resolve severity based on the populated payload
    payload["severity"] = resolve_severity(payload)
    
    return payload
