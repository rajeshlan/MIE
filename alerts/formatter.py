# alerts/formatter.py

def format_execution_intent(intent: dict) -> str:
    """
    Human-readable explanation of WHY the system wants to act.
    """

    lines = []
    lines.append("🚨 EXECUTION INTENT DETECTED")
    lines.append("-" * 40)

    lines.append(f"Symbol     : {intent.get('symbol')}")
    lines.append(f"Timeframe  : {intent.get('timeframe')}")
    lines.append(f"Strategy   : {intent.get('strategy')}")
    lines.append(f"Signal     : {intent.get('signal')}")
    lines.append(f"Regime     : {intent.get('regime')}")

    conf = intent.get("confidence")
    if conf is not None:
        lines.append(f"Confidence : {conf:.3f}")

    trust = intent.get("trust_score")
    if trust is not None:
        lines.append(f"Trust      : {trust:.3f}")

    lines.append(f"Action     : {intent.get('action')}")

    price = intent.get("price")
    if price:
        lines.append(f"Price      : {price}")

    entry = intent.get("entry")
    stop = intent.get("stop")
    target = intent.get("target")

    if entry and stop and target:
        lines.append("— Levels —")
        lines.append(f"Entry  : {entry}")
        lines.append(f"Stop   : {stop}")
        lines.append(f"Target : {target}")

    lines.append("-" * 40)
    return "\n".join(lines)
