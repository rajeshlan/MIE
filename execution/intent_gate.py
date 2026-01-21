# execution/intent_gate.py

from execution.intent_builder import ExecutionIntent


def is_execution_ready(intent) -> bool:
    """
    Hard gate for alerting & execution.
    Supports ExecutionIntent or dict.
    """

    if isinstance(intent, ExecutionIntent):
        return intent.is_valid()

    if not isinstance(intent, dict):
        return False

    required_fields = [
        "signal",
        "position",
        "entry",
        "stop",
        "target",
        "rr",
    ]

    for field in required_fields:
        if intent.get(field) is None:
            return False

    if intent.get("signal") not in ("BUY", "SELL"):
        return False

    if intent.get("position") not in ("LONG", "SHORT"):
        return False

    return True
