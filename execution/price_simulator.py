import random


class PriceSimulator:
    """
    PHASE-104 — Stateful simulated price movement.

    - Accumulative across scans
    - Safe for paper trading
    - Replay-compatible
    """

    @staticmethod
    def next_price(trade: dict) -> float:
        # --------------------------------------------------
        # Initialize last_price if missing
        # --------------------------------------------------
        if "last_price" not in trade:
            trade["last_price"] = trade["filled_entry"]

        last_price = trade["last_price"]
        position = trade["position"]

        # --------------------------------------------------
        # Small bounded movement (0.1% – 0.3%)
        # --------------------------------------------------
        move_pct = random.uniform(0.001, 0.003)

        if position == "LONG":
            new_price = last_price * (1 + move_pct)
        else:
            new_price = last_price * (1 - move_pct)

        # --------------------------------------------------
        # Persist state (in-memory mutation)
        # --------------------------------------------------
        trade["last_price"] = round(new_price, 2)
        return trade["last_price"]
