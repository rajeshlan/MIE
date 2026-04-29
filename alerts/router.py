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
        Unified method: emit()
        """
        # 📥 STEP 1: EXTRACT PAYLOAD
        if hasattr(event, "to_dict"):
            payload = event.to_dict()
        elif isinstance(event, dict):
            payload = event
        else:
            payload = getattr(event, "payload", {})

        # --------------------------------------------------
        # 🚫 1. IDLE SIGNAL GATE (BLOCK UNAPPROVED)
        # --------------------------------------------------
        is_execution = payload.get("type") == "EXECUTION_CONFIRMATION"
        
        # 🔥 FINAL FIX: Drop any signal that isn't approved unless it's an execution receipt
        if not payload.get("approved") and not is_execution:
            return 

        symbol = payload.get("symbol") or "UNKNOWN"
        
        # 🧪 DEBUG: ENTRY POINT
        print(f"\n🧪 [ROUTER] --- NEW SIGNAL DETECTED: {symbol} ---")

        # --------------------------------------------------
        # 🧠 2. CONTEXTUAL RE-ALERT (DEDUPLICATION)
        # --------------------------------------------------
        if not self.context.should_realert(payload):
            print(f"❌ [ROUTER] BLOCKED BY CONTEXT: {symbol} (Price/Metrics haven't changed enough)")
            return

        print(f"✅ [ROUTER] PASSED CONTEXT GATE: {symbol}")

        # --------------------------------------------------
        # 🚦 3. THROTTLE (RATE LIMITING)
        # --------------------------------------------------
        print(f"⛔ THROTTLE CHECK: {symbol}")
        
        if not self.throttle.should_emit(payload):
            # Bypass throttle only for critical execution confirmations
            if is_execution:
                print(f"⚠️ [ROUTER] THROTTLE HIT ON EXECUTION ALERT - BYPASSING TO ENSURE DELIVERY")
            else:
                print(f"⚠️ [ROUTER] THROTTLE BLOCKED: {symbol}")
                return 
        else:
            print(f"✅ [ROUTER] PASSED THROTTLE GATE: {symbol}")

        # --------------------------------------------------
        # 📣 4. SEND & RECORD
        # --------------------------------------------------
        print(f"🚀 [ROUTER] ALL GATES PASSED → DISPATCHING TO TELEGRAM: {symbol}")

        # Dispatch to the bot (Telegram)
        try:
            self.telegram.send(payload)
        except Exception as e:
            print(f"🚨 [ROUTER] TELEGRAM SEND CRASHED: {e}")

        # Sync with Live Event Stream for Dashboard tracking
        try:
            emit_event(
                "TELEGRAM_SENT",
                {
                    "symbol": symbol,
                    "severity": payload.get("severity") or "INFO",
                    "mode": payload.get("mode") or "PAPER",
                    "type": payload.get("type") or "SIGNAL"
                },
            )
        except Exception as e:
            print(f"⚠️ [ROUTER] Telemetry sync failed: {e}")

        # CRITICAL: Update context to ensure the NEXT signal is compared against this one
        self.context.record(payload)
        
        print(f"🏁 [ROUTER] PROCESS COMPLETE for {symbol}\n")