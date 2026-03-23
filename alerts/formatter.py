# alerts/formatter.py

import logging
# ✅ IMPORT CENTRALIZED FORMATTING TOOL
from utils.price_precision import format_price

logger = logging.getLogger("MIE")

def format_execution_intent(intent: dict) -> str:
    """
    Human-readable explanation of WHY the system wants to act.
    
    ✔ Hardened Null-Checks: Uses 'or' to catch NoneType values.
    ✔ Multi-Key Fallbacks: Supports timeframe/interval and trust/trust_score.
    ✔ Precision Formatting: Uses format_price for exchange-compliant display.
    ✔ Join Safety: Pre-emptively converts elements to strings to prevent crashes.
    """

    if not isinstance(intent, dict):
        return "⚠️ INVALID_ALERT_PAYLOAD"

    lines = []
    lines.append("🚨 **EXECUTION INTENT DETECTED**")
    lines.append("-" * 40)

    # --- Identity & Context (Hardened with 'or') ---
    symbol = intent.get('symbol') or 'UNKNOWN'
    lines.append(f"Symbol     : {symbol}")
    
    # ✅ FIX: Timeframe safeguard with prioritized fallbacks
    timeframe = intent.get('timeframe') or intent.get('interval') or '5m'
    lines.append(f"Timeframe  : {timeframe}")
    
    # ✅ FIX: Explicit 'or' fallback for Strategy, Signal, and Regime
    strategy = intent.get('strategy') or 'N/A'
    lines.append(f"Strategy   : {strategy}")
    
    signal = intent.get('signal') or 'N/A'
    lines.append(f"Signal     : {signal}")
    
    regime = intent.get('regime') or 'N/A'
    lines.append(f"Regime     : {regime}")

    # --- Metrics (Sanitized) ---
    conf = intent.get("confidence")
    if conf is not None:
        try:
            # Handle string-encoded numbers safely
            lines.append(f"Confidence : {float(conf):.3f}")
        except (ValueError, TypeError):
            lines.append(f"Confidence : {conf}")

    trust = intent.get("trust_score") or intent.get("trust")
    if trust is not None:
        try:
            lines.append(f"Trust      : {float(trust):.3f}")
        except (ValueError, TypeError):
            lines.append(f"Trust      : {trust}")

    # --- Execution Details ---
    action = intent.get('action') or 'EVALUATE'
    lines.append(f"Action     : {action}")

    price = intent.get("price")
    if price:
        # ✅ Using format_price for the current market price
        lines.append(f"Price      : {format_price(symbol, price)}")

    entry = intent.get("entry")
    stop = intent.get("stop")
    target = intent.get("target")

    # ✅ FIX: Apply pretty formatting to the trade levels
    if entry and stop and target:
        lines.append("")
        lines.append("— **Levels** —")
        lines.append(f"Entry  : {format_price(symbol, entry)}")
        lines.append(f"Stop   : {format_price(symbol, stop)}")
        lines.append(f"Target : {format_price(symbol, target)}")

    lines.append("-" * 40)

    # --------------------------------------------------
    # 🛡️ FINAL JOIN SAFETY (CRITICAL)
    # --------------------------------------------------
    # Convert any accidental None to empty string to prevent TypeError on join
    safe_lines = [str(x) if x is not None else "" for x in lines]
    return "\n".join(safe_lines)