# alerts/formatters/execution_intent.py

def format_execution_intent(payload: dict) -> str:
    """
    Safe formatter — NEVER crashes Telegram.
    
    ✔ 🧪 DEBUG: Logs exact input payload for troubleshooting.
    ✔ Uses a nested safe() helper to force string conversion.
    ✔ 🛡️ FALLBACK: Returns a basic emergency message if formatting fails.
    """
    # 🧾 DEBUG: TRACK INPUT
    print("🧾 FORMATTER INPUT:", payload)

    if not payload or not isinstance(payload, dict):
        return "⚠️ Received empty or invalid signal payload."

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
        # 🏗️ 2. PRIMARY MESSAGE CONSTRUCTION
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
        print(f"❌ PRIMARY FORMATTER FAILED: {e}")
        
        # --------------------------------------------------
        # 🔥 FALLBACK FORMATTER (NEVER RETURN NONE)
        # --------------------------------------------------
        try:
            fallback_symbol = payload.get("symbol", "UNKNOWN")
            fallback_side = payload.get("side") or payload.get("signal") or "N/A"
            fallback_entry = payload.get("entry") or payload.get("price") or "N/A"
            fallback_conf = payload.get("confidence", 0)

            return f"""
🚨 EMERGENCY SIGNAL LOG 🚨
Symbol: {fallback_symbol}
Side: {fallback_side}
Entry: {fallback_entry}
Confidence: {fallback_conf}
(Full formatting failed, but signal was captured)
            """.strip()
        except Exception as fallback_err:
            print(f"❌ TOTAL FORMATTER COLLAPSE: {fallback_err}")
            return "⚠️ A signal was detected but formatting completely failed. Check console logs."