# execution/trade_constructor.py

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
    rr: Optional[float] = 1.5,
    **kwargs,
) -> Optional[Dict[str, Any]]:
    """
    Builds a robust futures trade with dynamic precision and ATR-based protection.
    
    ✔ ATR GUARD: Rejects trades with < 0.1% volatility.
    ✔ FALLBACK FIX: Uses 0.5% volatility (FIX 3) if ATR data is missing.
    ✔ STOP GUARD: Prevents "Stop Explosions" by requiring a 0.1% min distance (FIX 2).
    ✔ VISIBILITY: Risk Debug Print for instant terminal feedback.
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
    # 🛡️ 3. RISK PARAMETERS
    # --------------------------------------------------
    atr_multiplier = 1.2
    
    try:
        safe_rr = float(rr) if rr is not None else 1.5
    except (ValueError, TypeError):
        logger.error(f"Invalid RR value '{rr}' for {symbol}. Defaulting to 1.5")
        safe_rr = 1.5
        
    final_rr = max(safe_rr, 1.5) 
    stop_distance = atr * atr_multiplier

    # --------------------------------------------------
    # 🎯 4. ENTRY / SL / TP CALCULATION
    # --------------------------------------------------
    side_upper = side.upper()
    if side_upper in ["BUY", "LONG", "UP"]:
        stop_loss = entry_price - stop_distance
        take_profit = entry_price + (stop_distance * final_rr)
    else:
        stop_loss = entry_price + stop_distance
        take_profit = entry_price - (stop_distance * final_rr)

    # --------------------------------------------------
    # ⚠️ 5. MATH GUARDS (STOP LOSS DISTANCE GUARD)
    # --------------------------------------------------
    risk = abs(entry_price - stop_loss)
    reward = abs(take_profit - entry_price)

    # ✅ FIX 2: MIN STOP DISTANCE (POST-CALCULATION GUARD)
    min_stop_pct = 0.001  # 0.1% floor
    if (risk / entry_price) < min_stop_pct:
        logger.warning(
            f"🚫 STOP TOO TIGHT | {symbol} | Calculated Risk: {risk:.6f} "
            f"({(risk/entry_price)*100:.3f}%) is < 0.1% floor. Skipping."
        )
        return None

    if risk <= 0:
        logger.warning(f"⚠️ ZERO RISK DISTANCE — skipping {symbol}")
        return None

    # --------------------------------------------------
    # ⏱️ 6. DYNAMIC TTL (TIME-TO-LIVE)
    # --------------------------------------------------
    max_hold = 15 if regime == "TRENDING" else 5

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

    # 🔥 FIX 4: RISK DEBUG PRINT (Instant Visibility)
    print(
        f"🔍 RISK DEBUG | {symbol} | stop_dist={risk:.4f} ({(risk/entry_price)*100:.2f}%) | "
        f"RR={trade['rr']} | side={trade['side']}"
    )

    # 🧠 VISIBILITY: LOGGING
    logger.info(
        f"🚀 TRADE BUILT | {symbol} | {trade['side']} | Entry: {trade['entry']} | "
        f"SL: {trade['stop']} | TP: {trade['target']} | "
        f"RR: {trade['rr']} | TTL: {max_hold}m"
    )

    return trade