# alerts/formatters/execution_intent.py

def format_execution_intent(payload: dict) -> str:
    """
    Safe formatter — NEVER crashes Telegram.
    
    ✔ Uses a nested safe() helper to force string conversion and handle None.
    ✔ Wrapped in a global try/except to prevent total pipeline failure.
    ✔ Strips leading/trailing whitespace for a clean Telegram bubble.
    """

    if not payload or not isinstance(payload, dict):
        return None

    # Helper to ensure we never join or format a NoneType
    def safe(val, default="-"):
        return str(val) if val is not None else default

    try:
        # --------------------------------------------------
        # 📥 1. DATA EXTRACTION (ALL KEYS SAFE)
        # --------------------------------------------------
        symbol = safe(payload.get("symbol"))
        timeframe = safe(payload.get("timeframe") or payload.get("interval"))
        strategy = safe(payload.get("strategy"))
        
        # Handle multiple possible naming conventions for direction
        side = safe(payload.get("side") or payload.get("position") or payload.get("signal")).upper()
        
        entry = safe(payload.get("entry") or payload.get("filled_entry"))
        stop = safe(payload.get("stop"))
        target = safe(payload.get("target"))
        leverage = str(payload.get("leverage", 3)) if payload.get("leverage") is not None else "3"

        # Format confidence if it's a number, otherwise use safe string
        raw_conf = payload.get("confidence")
        if isinstance(raw_conf, (int, float)):
            confidence = f"{float(raw_conf):.2%}"
        else:
            confidence = safe(raw_conf)
            
        mode = safe(payload.get("mode"), default="PAPER")

        # --------------------------------------------------
        # 🏗️ 2. MESSAGE CONSTRUCTION
        # --------------------------------------------------
        # Determine emoji based on side
        emoji = "🟢" if side in ("LONG", "BUY") else "🔴" if side in ("SHORT", "SELL") else "📊"

        message = f"""
{emoji} {symbol} · {timeframe}
⚙️ Strategy: {strategy}
📌 Side: {side}

🎯 Entry: {entry}
🛑 Stop: {stop}
💰 Target: {target}
🏋️ Leverage: {leverage}x

📈 Confidence: {confidence}
🧠 Mode: {mode}
        """.strip()

        return message

    except Exception as e:
        # Log the error but return None so the router knows not to send a broken message
        print(f"❌ FORMATTER ERROR: {e}")
        return None