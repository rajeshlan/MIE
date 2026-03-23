# alerts/throttle.py

class AlertThrottle:
    def __init__(self):
        pass

    def should_emit(self, payload: dict) -> bool:
        # ✅ Always allow for now (no throttling)
        return True