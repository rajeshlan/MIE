# execution/paper_exit_engine.py

from datetime import datetime, timezone


class PaperExitEngine:
    """
    PHASE-105 — PAPER EXIT ENGINE

    Exit priority:
    1) Stop Loss
    2) Take Profit
    3) Time-To-Live (TTL)
    """

    @staticmethod
    def evaluate(*, fill: dict, price: float) -> dict | None:
        """
        Evaluates SL, TP, then TTL.
        Returns exit dict or None.
        """

        side = fill["side"]
        entry = fill["filled_entry"]
        stop = fill["stop"]
        target = fill["target"]

        # ===============================
        # 1️⃣ STOP LOSS
        # ===============================
        if side == "BUY" and price <= stop:
            return PaperExitEngine._build_exit(
                fill=fill,
                price=price,
                reason="SL",
            )

        if side == "SELL" and price >= stop:
            return PaperExitEngine._build_exit(
                fill=fill,
                price=price,
                reason="SL",
            )

        # ===============================
        # 2️⃣ TAKE PROFIT
        # ===============================
        if side == "BUY" and price >= target:
            return PaperExitEngine._build_exit(
                fill=fill,
                price=price,
                reason="TP",
            )

        if side == "SELL" and price <= target:
            return PaperExitEngine._build_exit(
                fill=fill,
                price=price,
                reason="TP",
            )

        # ===============================
        # 3️⃣ TIME-BASED EXIT (TTL)
        # ===============================
        opened_at = fill.get("opened_at")
        max_hold = fill.get("max_hold_minutes")

        if opened_at and max_hold:
            opened_ts = datetime.fromisoformat(opened_at).replace(
                tzinfo=timezone.utc
            )
            now = datetime.now(timezone.utc)
            minutes_open = (now - opened_ts).total_seconds() / 60

            if minutes_open >= max_hold:
                return PaperExitEngine._build_exit(
                    fill=fill,
                    price=price,
                    reason="TTL",
                )

        return None

    # --------------------------------------------------
    @staticmethod
    def _build_exit(*, fill: dict, price: float, reason: str) -> dict:
        side = fill["side"]
        entry = fill["filled_entry"]

        pnl = (
            price - entry
            if side == "BUY"
            else entry - price
        )

        return {
            "execution_id": fill["execution_id"],
            "symbol": fill["symbol"],
            "side": side,
            "entry": entry,
            "exit_price": round(price, 2),
            "pnl": round(pnl, 2),
            "exit_reason": reason,
            "exited_at": datetime.utcnow().isoformat(),
            "mode": fill["mode"],
        }

    # --------------------------------------------------
    @staticmethod
    def force_exit(trade: dict, price: float, reason: str) -> dict:
        """
        PHASE-107 — Forced exit (TTL / emergency / manual)
        """

        entry = trade.get("filled_entry") or trade.get("entry")
        position = trade.get("position")

        if position == "LONG":
            pnl = round(price - entry, 2)
        else:
            pnl = round(entry - price, 2)

        return {
            "execution_id": trade["execution_id"],
            "symbol": trade["symbol"],
            "side": trade.get("side"),
            "entry": entry,
            "exit_price": price,
            "pnl": pnl,
            "exit_reason": reason,
            "exited_at": datetime.utcnow().isoformat(),
            "mode": trade.get("mode"),
        }
