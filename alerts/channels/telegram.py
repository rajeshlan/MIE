# alerts/channels/telegram.py

import os
import requests
from alerts.formatters.execution_intent import format_execution_intent


class TelegramChannel:
    def __init__(self):
        self.token = os.getenv("TELEGRAM_BOT_TOKEN")
        self.chat_id = os.getenv("TELEGRAM_CHAT_ID")

        if not self.token or not self.chat_id:
            raise RuntimeError("Telegram credentials not set")

        self.api_url = f"https://api.telegram.org/bot{self.token}/sendMessage"

    def send(self, payload: dict):
        from alerts.formatters.execution_intent import format_execution_intent

        SEVERITY_EMOJI = {
            "INFO": "ℹ️",
            "SETUP": "🟡",
            "EXECUTION": "🚨",
            "URGENT": "🔥",
        }

        text = format_execution_intent(payload)
        if not text:
            return  # Invalid / suppressed alert

        severity = payload.get("severity")
        emoji = SEVERITY_EMOJI.get(severity, "")

        text = f"{emoji} {severity}\n\n{text}"

        response = requests.post(
            self.api_url,
            json={
                "chat_id": self.chat_id,
                "text": text,
                "disable_web_page_preview": True,
            },
            timeout=10,
        )

        print("📨 TELEGRAM:", response.status_code)
