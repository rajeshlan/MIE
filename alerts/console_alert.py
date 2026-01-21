# alerts/console_alert.py

from alerts.formatter import format_execution_intent


def emit_console_alert(intent: dict):
    """
    Console-only alert emitter.
    No side effects. No execution.
    """

    if not intent:
        return

    message = format_execution_intent(intent)
    print(message)
