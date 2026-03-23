# alerts/router.py

from telemetry.live_event_stream import emit_event
from alerts.channels.telegram import TelegramChannel
from alerts.context_store import AlertContextStore

class AlertRouter:
    """
    The central traffic controller for all alerts.
    
    ✔ Phase-51.1: Contextual Filtering (No spamming the same price)
    ✔ Rate Limiting: Global Throttling (No API bans)
    ✔ Telemetry: Syncs sent alerts to the Live Dashboard
    ✔ 🧪 DEBUG: Visible pass/fail logs for every signal gate
    """

    def __init__(self, throttle):
        self.throttle = throttle
        self.context = AlertContextStore()
        self.telegram = TelegramChannel()

    def emit(self, event):
        """
        Routes AlertEvents through safety gates to Telegram.
        """
        # 🧪 DEBUG: ENTRY POINT
        print("\n🧪 [ROUTER] --- NEW SIGNAL DETECTED ---")

        # Handle both raw dicts and AlertEvent objects
        if hasattr(event, "to_dict"):
            payload = event.to_dict()
        elif isinstance(event, dict):
            payload = event
        else:
            payload = getattr(event, "payload", {})

        symbol = payload.get("symbol") or "UNKNOWN"

        # --------------------------------------------------
        # 🧠 GATE 1: CONTEXTUAL RE-ALERT (DEDUPLICATION)
        # --------------------------------------------------
        if not self.context.should_realert(payload):
            print(f"❌ [ROUTER] BLOCKED BY CONTEXT: {symbol} (Price/Metrics haven't changed enough)")
            return

        print(f"✅ [ROUTER] PASSED CONTEXT GATE: {symbol}")

        # --------------------------------------------------
        # 🚦 GATE 2: THROTTLE (RATE LIMITING)
        # --------------------------------------------------
        if not self.throttle.should_emit(payload):
            print(f"❌ [ROUTER] BLOCKED BY THROTTLE: {symbol} (Rate limit reached)")
            return

        print(f"✅ [ROUTER] PASSED THROTTLE GATE: {symbol}")

        # --------------------------------------------------
        # 📣 GATE 3: SEND & RECORD
        # --------------------------------------------------
        print(f"🚀 [ROUTER] ALL GATES PASSED → DISPATCHING TO TELEGRAM: {symbol}")

        # Dispatch to the bot
        self.telegram.send(payload)

        # Sync with Live Event Stream for Dashboard tracking
        try:
            emit_event(
                "TELEGRAM_SENT",
                {
                    "symbol": symbol,
                    "severity": payload.get("severity") or "INFO",
                    "mode": payload.get("mode") or "PAPER",
                },
            )
        except Exception as e:
            print(f"⚠️ [ROUTER] Telemetry sync failed: {e}")

        # CRITICAL: Update context to ensure the NEXT signal is compared against this one
        self.context.record(payload)
        
        print(f"🏁 [ROUTER] PROCESS COMPLETE for {symbol}\n")