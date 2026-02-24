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

    # --------------------------------------------------
    # 📣 SEND MESSAGE
    # --------------------------------------------------
    def send(self, payload: dict):

        SEVERITY_EMOJI = {
            "INFO": "ℹ️",
            "SETUP": "🟡",
            "EXECUTION": "🚨",
            "URGENT": "🔥",
        }

        # --------------------------------------------------
        # FORMAT MESSAGE
        # --------------------------------------------------
        text = format_execution_intent(payload)
        if not text:
            return  # Suppressed / invalid alert

        # --------------------------------------------------
        # SEVERITY HANDLING (payload-driven)
        # --------------------------------------------------
        severity = payload.get("severity", "INFO")
        emoji = SEVERITY_EMOJI.get(severity, "")

        header = f"{emoji} {severity}".strip()
        final_text = f"{header}\n\n{text}"

        # --------------------------------------------------
        # SEND TO TELEGRAM
        # --------------------------------------------------
        try:
            response = requests.post(
                self.api_url,
                json={
                    "chat_id": self.chat_id,
                    "text": final_text,
                    "disable_web_page_preview": True,
                },
                timeout=10,
            )

            print("📨 TELEGRAM:", response.status_code)

        except Exception as e:
            print("❌ TELEGRAM SEND FAILED:", e)
