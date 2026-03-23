# execution/shadow_executor.py

def _get_shadow_precision(symbol: str) -> int:
    """
    Local precision helper to ensure shadow trades match 
    the exchange-specific rounding of the main engine.
    """
    symbol_upper = str(symbol).upper()
    if any(x in symbol_upper for x in ["XRP", "DOGE", "ADA", "TRX"]):
        return 4
    elif "BTC" in symbol_upper:
        return 1
    return 2

def shadow_executor(decision: dict, force: bool = False) -> dict | None:
    """
    PHASE-129 — SHADOW EXECUTION ENGINE
    Generates synthetic trade geometry for REPLAY/BACKTEST modes.
    
    ✔ Precision Fix: Uses dynamic rounding based on symbol.
    ✔ Geometry: Standard 2% Stop / 4% Target (2.0 RR) as default baseline.
    """
    # --------------------------------------------------
    # 🔒 APPROVAL / FORCE GATE
    # --------------------------------------------------
    if not decision.get("approved") and not force:
        return None

    # --------------------------------------------------
    # 🧪 REPLAY / BACKTEST ONLY
    # --------------------------------------------------
    if decision.get("mode") not in ("REPLAY", "BACKTEST"):
        return None

    symbol = decision.get("symbol", "UNKNOWN")
    price = decision.get("price")
    
    if price is None:
        return None

    entry = float(price)
    signal = str(decision.get("signal", "")).upper()

    if signal not in ("BUY", "SELL", "LONG", "SHORT"):
        return None

    # --------------------------------------------------
    # 🎯 DIRECTION-AWARE GEOMETRY (2% SL / 4% TP)
    # --------------------------------------------------
    if signal in ("SELL", "SHORT"):
        stop = entry * 1.02
        target = entry * 0.96
    else:  # BUY / LONG
        stop = entry * 0.98
        target = entry * 1.04

    # --------------------------------------------------
    # 🛠️ PRECISION & RR CALCULATION
    # --------------------------------------------------
    p = _get_shadow_precision(symbol)
    
    risk_dist = abs(entry - stop)
    if risk_dist == 0:
        return None
        
    rr = round(abs(target - entry) / risk_dist, 2)

    return {
        "shadow": True,
        "symbol": symbol,
        "entry": round(entry, p),
        "stop": round(stop, p),
        "target": round(target, p),
        "rr": rr,
        "method": "fixed_percentage_shadow"
    }