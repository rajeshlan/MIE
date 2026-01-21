#execution/shadow_executor

def shadow_executor(decision: dict, force: bool = False) -> dict | None:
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

    price = decision.get("price")
    if price is None:
        return None

    entry = float(price)
    signal = decision.get("signal")

    if signal not in ("BUY", "SELL"):
        return None

    # --------------------------------------------------
    # 🎯 DIRECTION-AWARE GEOMETRY
    # BUY  → LONG
    # SELL → SHORT
    # --------------------------------------------------
    if signal == "SELL":
        stop = entry * 1.02
        target = entry * 0.96
    else:  # BUY
        stop = entry * 0.98
        target = entry * 1.04

    rr = round(abs(target - entry) / abs(entry - stop), 2)

    return {
        "shadow": True,
        "entry": round(entry, 2),
        "stop": round(stop, 2),
        "target": round(target, 2),
        "rr": rr,
    }
