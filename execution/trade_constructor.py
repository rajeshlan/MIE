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
    
    ✔ Defensive RR: Handles NoneType or invalid RR inputs gracefully.
    ✔ Precision Fix: Uses centralized round_price for exchange-compliant decimals.
    ✔ Fallback Volatility: 0.2% price-offset if ATR data is missing.
    """

    # --------------------------------------------------
    # 📊 VALIDATION & VOLATILITY FALLBACK
    # --------------------------------------------------
    if not entry_price or entry_price <= 0:
        logger.warning(f"REJECTED | {symbol} | Invalid entry_price: {entry_price}")
        return None

    # ✅ SAFE FALLBACK: If ATR is missing or zero, use 0.2% of entry price
    if atr is None or atr <= 0:
        fallback_atr = entry_price * 0.002
        logger.info(f"⚠️ ATR missing for {symbol} — using fallback volatility ({fallback_atr:.4f})")
        atr = fallback_atr

    # --------------------------------------------------
    # 🛡️ RISK PARAMETERS (DEFENSIVE FIX)
    # --------------------------------------------------
    atr_multiplier = 1.2
    
    # ✅ FIX: Ensure rr is a float and meets the minimum threshold of 1.5
    try:
        safe_rr = float(rr) if rr is not None else 1.5
    except (ValueError, TypeError):
        logger.error(f"Invalid RR value '{rr}' for {symbol}. Defaulting to 1.5")
        safe_rr = 1.5
        
    final_rr = max(safe_rr, 1.5) 
    stop_distance = atr * atr_multiplier

    # --------------------------------------------------
    # 🎯 ENTRY / SL / TP CALCULATION
    # --------------------------------------------------
    side_upper = side.upper()
    if side_upper in ["BUY", "LONG", "UP"]:
        stop_loss = entry_price - stop_distance
        take_profit = entry_price + (stop_distance * final_rr)
    else:
        # Defaults to SELL/SHORT logic
        stop_loss = entry_price + stop_distance
        take_profit = entry_price - (stop_distance * final_rr)

    # --------------------------------------------------
    # ⚠️ MATH GUARDS
    # --------------------------------------------------
    risk = abs(entry_price - stop_loss)
    reward = abs(take_profit - entry_price)

    if risk <= 0:
        logger.warning(f"⚠️ ZERO RISK DISTANCE — skipping {symbol}")
        return None

    # --------------------------------------------------
    # ⏱️ DYNAMIC TTL (TIME-TO-LIVE)
    # --------------------------------------------------
    # Trending markets get more "room to breathe" (15m vs 5m)
    max_hold = 15 if regime == "TRENDING" else 5

    # --------------------------------------------------
    # 📝 BUILD CANONICAL TRADE OBJECT (USING CENTRALIZED PRECISION)
    # --------------------------------------------------
    trade = {
        "symbol": symbol,
        "side": side_upper,
        # ✅ REPLACED OLD ROUND() WITH ROUND_PRICE()
        "entry": round_price(symbol, entry_price),
        "stop": round_price(symbol, stop_loss),
        "target": round_price(symbol, take_profit),
        "rr": round(reward / risk, 2) if risk != 0 else 0,
        "max_hold_minutes": max_hold,
    }

    # 🧠 VISIBILITY: LOGGING
    logger.info(
        f"🚀 TRADE BUILT | {symbol} | {trade['side']} | Entry: {trade['entry']} | "
        f"SL: {trade['stop']} | TP: {trade['target']} | "
        f"RR: {trade['rr']} | TTL: {max_hold}m"
    )

    return trade