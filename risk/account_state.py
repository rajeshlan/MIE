# risk/account_state.py

class AccountState:
    """
    Minimal account snapshot for risk evaluation (Phase 1).
    """

    def __init__(self, equity: float = 1000.0):
        self.equity = equity

    def __repr__(self):
        return f"AccountState(equity={self.equity})"
