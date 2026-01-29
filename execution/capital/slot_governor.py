# execution/capital/slot_governor.py

class SlotGovernor:
    """
    Hard limit on maximum concurrent active trades.
    """

    def __init__(self, max_slots: int):
        self.max_slots = max_slots

    def allow(self, active_trades: dict) -> bool:
        """
        Returns True if a new trade can be opened.
        """
        active_count = len(active_trades)
        return active_count < self.max_slots

    def remaining_slots(self, active_trades: dict) -> int:
        return max(self.max_slots - len(active_trades), 0)
