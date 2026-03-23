# dashboard/loaders/symbols_loader.py

from dashboard.state import load_symbol_scan
from dashboard.loaders.decision_loader import load_latest_decisions


def load_symbols():
    """
    Returns symbol list with activity status
    based on latest scan output and decisions (dashboard-safe).
    Uses most recent decision per symbol for regime/reason.
    """

    scan = load_symbol_scan() or []
    decisions = load_latest_decisions(limit=500) or []

    if not scan and not decisions:
        return []

    # Build symbol -> latest row (decisions first, then scan)
    by_symbol = {}
    for row in decisions:
        sym = row.get("symbol")
        if sym:
            by_symbol[sym] = row
    for row in scan:
        sym = row.get("symbol")
        if sym and sym not in by_symbol:
            by_symbol[sym] = row

    rows = []
    for sym, row in by_symbol.items():
        verdict = row.get("verdict", "IDLE")
        if hasattr(verdict, "name"):
            status = verdict.name
        elif isinstance(verdict, str) and "Verdict." in verdict:
            status = verdict.replace("Verdict.", "")
        else:
            status = str(verdict) if verdict else "IDLE"

        regime = row.get("regime")
        if hasattr(regime, "name"):
            regime = regime.name
        regime = regime or "—"

        reason = row.get("reason") or row.get("notes")
        if isinstance(reason, list):
            reason = ", ".join(str(x) for x in reason) if reason else "—"
        reason = reason or "—"

        rows.append({
            "symbol": sym,
            "status": status,
            "regime": regime,
            "reason": reason,
        })

    return rows
