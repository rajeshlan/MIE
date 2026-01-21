# alerts/router.py

from alerts.channels.telegram import TelegramChannel
from alerts.context_store import AlertContextStore


class AlertRouter:
    def __init__(self, throttle):
        self.throttle = throttle
        self.context = AlertContextStore()
        self.telegram = TelegramChannel()

    def emit(self, event):
        payload = event.to_dict()

        # --------------------------------------------------
        # 🧠 PHASE-51.1 — CONTEXTUAL RE-ALERT GATE
        # --------------------------------------------------
        if not self.context.should_realert(payload):
            return

        # --------------------------------------------------
        # 🚦 THROTTLE GATE
        # --------------------------------------------------
        if not self.throttle.should_emit(payload):
            return

        # --------------------------------------------------
        # 📣 EMIT + RECORD
        # --------------------------------------------------
        self.telegram.send(payload)
        self.context.record(payload)
