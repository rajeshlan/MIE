from datetime import datetime


class WSHealthStore:
    """
    Symbol-level WS health memory.
    NOT trust. NOT performance.
    Data integrity only.
    """

    def __init__(self):
        self.state = {}

    def update(self, symbol: str, result):
        self.state[symbol] = {
            "trusted": result.trusted,
            "drift": round(result.drift_score, 6),
            "gaps": result.gap_count,
            "reason": result.reason,
            "updated_at": datetime.utcnow().isoformat(),
        }

    def is_trusted(self, symbol: str) -> bool:
        return self.state.get(symbol, {}).get("trusted", False)

    def snapshot(self):
        return self.state.copy()
