# alerts/payloads.py

from datetime import datetime


def resolve_severity(payload: dict) -> str:
    if payload.get("synthetic"):
        return "INFO"

    if payload.get("signal") is None:
        return "INFO"

    confidence = payload.get("confidence") or 0
    trust = payload.get("trust")

    if confidence >= 0.8 and trust is not None and trust >= 0.6:
        return "URGENT"

    if payload.get("entry") and payload.get("stop") and payload.get("target"):
        return "EXECUTION"

    return "SETUP"


def build_alert_payload(intent: dict, *, mode: str) -> dict:
    payload = {
        "type": "EXECUTION_INTENT",

        # Meta
        "timestamp": datetime.utcnow().isoformat(),
        "mode": mode,

        # Identity
        "symbol": intent.get("symbol"),
        "timeframe": intent.get("timeframe"),
        "strategy": intent.get("strategy"),

        # Direction
        "signal": intent.get("signal"),
        "position": intent.get("position"),

        # Price geometry
        "entry": intent.get("entry"),
        "stop": intent.get("stop"),
        "target": intent.get("target"),
        "rr": intent.get("rr"),

        # Context
        "confidence": intent.get("confidence"),
        "regime": intent.get("regime"),
        "trust": intent.get("trust_score"),

        # Flags
        "synthetic": bool(intent.get("synthetic", False)),
    }

    payload["severity"] = resolve_severity(payload)
    return payload
