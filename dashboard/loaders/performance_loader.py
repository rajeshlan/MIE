# dashboard/loaders/performance_loader.py

from execution.state.paper_trade_store import PaperTradeStore
from datetime import datetime


def _as_dt(value):
    if not value:
        return None
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except Exception:
        return None


def load_performance(mode: str = "LIVE_DRY_RUN", start_date=None, end_date=None) -> dict:

    modes = [mode] if mode != "ALL" else ["REPLAY", "LIVE_DRY_RUN", "LIVE"]
    closed = []
    for m in modes:
        closed.extend(PaperTradeStore.get_closed(m))

    if start_date or end_date:
        filtered = []
        for trade in closed:
            ts = _as_dt(trade.get("closed_at") or trade.get("opened_at"))
            if ts is None:
                continue
            d = ts.date()
            if start_date and d < start_date:
                continue
            if end_date and d > end_date:
                continue
            filtered.append(trade)
        closed = filtered

    if not closed:
        return {
            "total": 0,
            "wins": 0,
            "losses": 0,
            "win_rate": 0.0,
            "total_pnl": 0.0,
            "avg_pnl": 0.0,
            "trades": [],
        }

    wins = 0
    losses = 0
    total_pnl = 0.0

    for trade in closed:
        pnl = float(trade.get("pnl", 0))
        total_pnl += pnl

        if pnl > 0:
            wins += 1
        else:
            losses += 1

    total = len(closed)
    win_rate = (wins / total) * 100 if total > 0 else 0
    avg_pnl = total_pnl / total if total > 0 else 0

    return {
        "total": total,
        "wins": wins,
        "losses": losses,
        "win_rate": round(win_rate, 2),
        "total_pnl": round(total_pnl, 4),
        "avg_pnl": round(avg_pnl, 4),
        "trades": closed,
    }
