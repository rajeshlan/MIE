import logging
from typing import Optional, Dict, Any
# ✅ IMPORT CENTRALIZED PRECISION TOOL
from utils.price_precision import round_price

logger = logging.getLogger("MIE")

def build_futures_trade_from_atr(
    symbol: str,
    side: str,
    entry_price: float,
    atr: Optional[float] = None,
    regime: str = "RANGE",
    rr: Optional[float] = 2.0,  # 🔥 FIXED: Defaulting to 2.0
    **kwargs,
) -> Optional[Dict[str, Any]]:
    """
    Builds a robust futures trade with dynamic precision and ATR-based protection.
    
    ✔ 🧠 1:2 MINIMUM R:R: Forced 2.0 ratio to ensure positive expectancy.
    ✔ ATR GUARD: Rejects trades with < 0.1% volatility.
    ✔ FALLBACK FIX: Uses 0.5% volatility if ATR data is missing.
    ✔ STOP GUARD: Prevents "Stop Explosions" by requiring a 0.1% min distance.
    """

    # --------------------------------------------------
    # 📊 1. VALIDATION & VOLATILITY FALLBACK
    # --------------------------------------------------
    if not entry_price or entry_price <= 0:
        logger.warning(f"REJECTED | {symbol} | Invalid entry_price: {entry_price}")
        return None

    # ✅ FIX 3: STRONGER FALLBACK ATR (0.5% for safer stop distance)
    if atr is None or atr <= 0:
        fallback_atr = entry_price * 0.005 
        logger.info(f"⚠️ ATR missing for {symbol} — using safer 0.5% fallback ({fallback_atr:.4f})")
        atr = fallback_atr

    # --------------------------------------------------
    # 🛡️ 2. ATR QUALITY FILTER
    # --------------------------------------------------
    min_atr_pct = 0.001 
    volatility_threshold = entry_price * min_atr_pct
    
    if atr < volatility_threshold:
        logger.warning(
            f"🚫 ATR TOO LOW | {symbol} | ATR: {atr:.6f} < Threshold: {volatility_threshold:.6f} "
            f"(Volatility < 0.1%) — Skipping Trade."
        )
        return None

    # --------------------------------------------------
    # 🛡️ 3. RISK PARAMETERS (FORCED 1:2 R:R)
    # --------------------------------------------------
    atr_multiplier = 1.2
    
    # 🔥 STEP 4: FORCE 1:2 MINIMUM
    RR_RATIO = 2.0
    
    try:
        # Use the higher value between strategy input and our hard 2.0 floor
        input_rr = float(rr) if rr is not None else RR_RATIO
        final_rr = max(input_rr, RR_RATIO) 
    except (ValueError, TypeError):
        final_rr = RR_RATIO
        
    stop_distance = atr * atr_multiplier

    # --------------------------------------------------
    # 🎯 4. ENTRY / SL / TP CALCULATION
    # --------------------------------------------------
    side_upper = side.upper()
    if side_upper in ["BUY", "LONG", "UP"]:
        stop_loss = entry_price - stop_distance
        # 🔥 Forced Calculation
        take_profit = entry_price + (stop_distance * final_rr)
    else:
        stop_loss = entry_price + stop_distance
        # 🔥 Forced Calculation
        take_profit = entry_price - (stop_distance * final_rr)

    # --------------------------------------------------
    # ⚠️ 5. MATH GUARDS (STOP LOSS DISTANCE GUARD)
    # --------------------------------------------------
    risk = abs(entry_price - stop_loss)
    reward = abs(take_profit - entry_price)

    # ✅ FIX 2: MIN STOP DISTANCE (0.1% floor)
    min_stop_pct = 0.001 
    if (risk / entry_price) < min_stop_pct:
        logger.warning(f"🚫 STOP TOO TIGHT | {symbol} | Risk: {(risk/entry_price)*100:.3f}% < 0.1% floor.")
        return None

    if risk <= 0:
        return None

    # --------------------------------------------------
    # ⏱️ 6. DYNAMIC TTL (TIME-TO-LIVE)
    # --------------------------------------------------
    if regime == "TRENDING":
        max_hold = 30
    elif regime == "RANGING":
        max_hold = 15
    else:
        max_hold = 10 

    # --------------------------------------------------
    # 📝 7. BUILD CANONICAL TRADE OBJECT
    # --------------------------------------------------
    trade = {
        "symbol": symbol,
        "side": side_upper,
        "entry": round_price(symbol, entry_price),
        "stop": round_price(symbol, stop_loss),
        "target": round_price(symbol, take_profit),
        "rr": round(reward / risk, 2) if risk != 0 else 0,
        "max_hold_minutes": max_hold,
    }

    # 🔥 FIX 4: RISK DEBUG PRINT
    print(
        f"🔍 RISK DEBUG | {symbol} | stop_dist={risk:.4f} ({(risk/entry_price)*100:.2f}%) | "
        f"RR={trade['rr']} | side={trade['side']} | TTL={max_hold}m"
    )

    logger.info(f"🚀 TRADE BUILT | {symbol} | {trade['side']} | RR: {trade['rr']}")

    return trade