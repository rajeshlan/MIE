# execution/safety_ledger.py

class SafetyLedger:
    """
    Tracks safety events like:
    - Daily loss hits
    - Consecutive losses
    - Pause triggers
    """

    def __init__(self):
        self.daily_loss_hits = 0
        self.consecutive_losses = 0
        self.pauses = 0

    def record_trade(self, pnl: float):
        if pnl < 0:
            self.consecutive_losses += 1
            self.daily_loss_hits += 1
        else:
            self.consecutive_losses = 0

    def trigger_pause(self):
        self.pauses += 1

    def snapshot(self):
        return {
            "daily_loss_hits": self.daily_loss_hits,
            "consecutive_losses": self.consecutive_losses,
            "pauses": self.pauses,
        }
