# dashboard/loaders/symbols_loader.py

from dashboard.state import load_symbol_scan


def load_symbols():
    """
    Returns symbol list with activity status
    based on latest scan output (dashboard-safe).
    """

    scan = load_symbol_scan()

    if not scan:
        return []

    seen = set()
    rows = []

    for row in scan:
        sym = row.get("symbol")
        if not sym or sym in seen:
            continue

        seen.add(sym)
        rows.append(
            {
                "symbol": sym,
                "status": row.get("verdict", "IDLE"),
                "regime": row.get("regime"),
                "reason": row.get("reason"),
            }
        )

    return rows
