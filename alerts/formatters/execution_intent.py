def format_execution_intent(payload: dict) -> str:
    """
    Formats execution intent for Telegram.
    Unified, human-readable, execution-safe.
    """

    if not isinstance(payload, dict):
        return None

    symbol = payload.get("symbol", "UNKNOWN")
    timeframe = payload.get("timeframe", "")
    strategy = payload.get("strategy", "N/A")
    regime = payload.get("regime", "N/A")
    confidence = payload.get("confidence", "N/A")
    mode = payload.get("mode", "N/A")

    position = payload.get("position") or payload.get("side")

    if position in ("LONG", "BUY"):
        emoji = "🟢"
        direction = "LONG"
    elif position in ("SHORT", "SELL"):
        emoji = "🔴"
        direction = "SHORT"
    else:
        return None

    entry_price = payload.get("filled_entry") or payload.get("entry")

    lines = [
        f"{emoji} EXECUTION SIGNAL",
        "",
        f"{symbol} · {timeframe}",
        f"🧠 Strategy: {strategy}",
        f"🌊 Regime: {regime}",
        "",
        f"Direction: {direction}",
        f"🎯 Entry: {entry_price}",
        f"🛑 Stop: {payload.get('stop')}",
        f"🏁 Target: {payload.get('target')}",
        f"⚖️ RR: {payload.get('rr')}",
        "",
        f"Confidence: {confidence}",
        f"Mode: {mode}",
    ]

    return "\n".join(lines)