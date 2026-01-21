# alerts/events.py

class AlertEvent:
    def __init__(self, payload: dict):
        self.payload = payload

    def to_dict(self):
        return self.payload
