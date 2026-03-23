# alerts/console_alert.py

from alerts.formatter import format_execution_intent


def emit_console_alert(intent: dict):
    """
    Console-only alert emitter.
    Standardizes output for terminal viewing.
    
    ✔ No side effects
    ✔ No execution logic
    ✔ ✅ FIX: Silently drops empty/None messages to prevent log pollution
    """

    if not intent:
        return

    # Generate the human-readable string
    message = format_execution_intent(intent)

    # --------------------------------------------------
    # 🛡️ VALIDATION GUARD
    # --------------------------------------------------
    # If the formatter returned None (invalid payload), 
    # we exit early to avoid printing "None" to the console.
    if not message:
        return

    # Final Output
    print(message)
