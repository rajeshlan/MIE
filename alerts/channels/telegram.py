# alerts/channels/telegram.py

import os
import requests
from alerts.formatters.execution_intent import format_execution_intent

class TelegramChannel:
    """
    Handles the final delivery of messages to a Telegram Bot.
    
    ✔ 100% CRASH-PROOF: Removed 'parse_mode' to prevent Markdown parsing errors.
    ✔ ROBUST: Prevents crashes if environment variables are missing.
    ✔ DEBUG-READY: Logs failed payloads and status codes for quick troubleshooting.
    """

    def __init__(self):
        self.token = os.getenv("TELEGRAM_BOT_TOKEN")
        self.chat_id = os.getenv("TELEGRAM_CHAT_ID")

        if not self.token or not self.chat_id:
            # Print warning but don't crash the engine
            print("⚠️ [CRITICAL] Telegram credentials (TOKEN/CHAT_ID) are missing!")
            self.api_url = None
        else:
            self.api_url = f"https://api.telegram.org/bot{self.token}/sendMessage"

    def send(self, payload: dict):
        """
        Sends the formatted payload to the configured Telegram chat.
        """
        # 🔍 STEP 5 — TELEGRAM FINAL CHECK
        print("📤 TELEGRAM PAYLOAD:", payload)

        if not self.api_url:
            print("❌ TELEGRAM ABORTED: No API URL (Check your .env credentials)")
            return

        symbol = payload.get('symbol', 'UNKNOWN')
        
        # --------------------------------------------------
        # 1. FORMAT MESSAGE (STRIP-MODE)
        # --------------------------------------------------
        # Using our hardened formatter to get the raw text string
        try:
            text = format_execution_intent(payload)
        except Exception as e:
            print(f"🚨 FORMATTER CRASHED for {symbol}: {e}")
            return
        
        if not text:
            print(f"⚠️ [DEBUG] TELEGRAM_CHANNEL: Formatter returned None for {symbol}. Suppressing.")
            return

        # --------------------------------------------------
        # 2. SEVERITY MAPPING
        # --------------------------------------------------
        SEVERITY_EMOJI = {
            "INFO": "ℹ️",
            "SETUP": "🟡",
            "EXECUTION": "🚨",
            "URGENT": "🔥",
        }
        
        severity = payload.get("severity") or "INFO"
        emoji = SEVERITY_EMOJI.get(severity, "ℹ️")
        
        final_text = f"{emoji} {severity}\n\n{text}"

        # --------------------------------------------------
        # 3. DISPATCH (PLAIN TEXT ONLY)
        # --------------------------------------------------
        try:
            # ✅ FINAL FIX: We do NOT send 'parse_mode'. 
            # This ensures symbols like BTC_USDT never trigger a 400 Bad Request.
            response = requests.post(
                self.api_url,
                json={
                    "chat_id": self.chat_id,
                    "text": final_text,
                    "disable_web_page_preview": True,
                },
                timeout=10,
            )

            if response.status_code != 200:
                print(f"❌ TELEGRAM API ERROR: {response.status_code} | {response.text}")
                # Helpful for debugging what specific character caused a stir
                print(f"FAILED PAYLOAD: {final_text}")
            else:
                print(f"📨 TELEGRAM SUCCESS: {symbol}")

        except Exception as e:
            print(f"❌ TELEGRAM NETWORK FAILURE for {symbol}: {e}")

    def test_connection(self):
        """
        Utility to verify the bot is alive and credentials work.
        """
        if not self.api_url: 
            return False
        try:
            r = requests.get(f"https://api.telegram.org/bot{self.token}/getMe")
            return r.status_code == 200
        except:
            return False