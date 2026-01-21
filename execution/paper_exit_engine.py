# execution/paper_exit_engine.py

from datetime import datetime


class PaperExitEngine:
    """
    PHASE-104 — PAPER EXIT ENGINE

    Evaluates TP / SL exits using live price updates.
    No real execution. No exchange calls.
    """

    @staticmethod
    def evaluate(*, fill: dict, price: float):
        if not fill or price is None:
            return None

        position = fill["position"]
        entry = fill["filled_entry"]
        stop = fill["stop"]
        target = fill["target"]

        outcome = None
        exit_price = None

        if position == "LONG":
            if price <= stop:
                outcome = "SL"
                exit_price = stop
            elif price >= target:
                outcome = "TP"
                exit_price = target

        if position == "SHORT":
            if price >= stop:
                outcome = "SL"
                exit_price = stop
            elif price <= target:
                outcome = "TP"
                exit_price = target

        if not outcome:
            return None

        pnl = (
            exit_price - entry
            if position == "LONG"
            else entry - exit_price
        )

        return {
            **fill,
            "exit_price": round(exit_price, 2),
            "pnl": round(pnl, 2),
            "outcome": outcome,
            "closed_at": datetime.utcnow().isoformat(),
        }
