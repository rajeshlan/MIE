def format_execution_intent(payload: dict) -> str:
    """
    Formats execution intent for Telegram.
    Unified, human-readable, execution-safe.
    """

    signal = payload.get("signal")
    position = payload.get("position")

    if signal == "BUY":
        emoji = "🟢"
        direction = "LONG"
    elif signal == "SELL":
        emoji = "🔴"
        direction = "SHORT"
    else:
        return None

    lines = [
        f"{emoji} EXECUTION SIGNAL",
        "",
        f"{payload.get('symbol')} · {payload.get('timeframe')}",
        f"🧠 Strategy: {payload.get('strategy')}",
        f"🌊 Regime: {payload.get('regime')}",
        "",
        f"Direction: {direction}",
        f"🎯 Entry: {payload.get('entry')}",
        f"🛑 Stop: {payload.get('stop')}",
        f"🏁 Target: {payload.get('target')}",
        f"⚖️ RR: {payload.get('rr')}",
        "",
        f"Confidence: {payload.get('confidence')}",
        f"Mode: {payload.get('mode')}",
    ]

    return "\n".join(lines)
