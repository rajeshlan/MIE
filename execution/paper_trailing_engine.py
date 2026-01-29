# execution/paper_trailing_engine.py

class PaperTrailingEngine:
    """
    ATR-based trailing stop logic.
    SAFE:
    - No execution authority
    - No exits triggered here
    - Only mutates SL when allowed
    """

    @staticmethod
    def update(trade: dict, price: float, atr: float) -> bool:
        """
        Returns True if SL was updated.
        """

        if atr <= 0:
            return False

        side = trade.get("side") or trade.get("position")
        entry = trade.get("entry") or trade.get("filled_entry")
        stop = trade.get("stop")

        if not entry or not stop:
            return False

        # -----------------------------
        # LONG TRADE
        # -----------------------------
        if side in ("BUY", "LONG"):
            # trail distance = 1 * ATR
            new_sl = price - atr

            # never loosen risk
            if new_sl <= stop:
                return False

            # protect entry once price > entry + ATR
            if price > entry + atr:
                new_sl = max(new_sl, entry)

            trade["stop"] = round(new_sl, 2)
            trade["trailing_active"] = True
            return True

        # -----------------------------
        # SHORT TRADE (future-safe)
        # -----------------------------
        if side in ("SELL", "SHORT"):
            new_sl = price + atr

            if new_sl >= stop:
                return False

            if price < entry - atr:
                new_sl = min(new_sl, entry)

            trade["stop"] = round(new_sl, 2)
            trade["trailing_active"] = True
            return True

        return False
