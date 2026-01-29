# execution/intent_gate.py


def is_execution_ready(intent, execution_ctx) -> bool:
    """
    Final execution readiness gate.
    Accepts ExecutionContext object.
    """

    # --------------------------------------------------
    # 🔒 HARD FREEZE
    # --------------------------------------------------
    if getattr(execution_ctx, "frozen", False):
        print("⛔ EXECUTION FROZEN")
        return False

    # --------------------------------------------------
    # 🧪 DRY RUN ALWAYS ALLOWED
    # --------------------------------------------------
    if getattr(execution_ctx, "dry_run", False):
        return True

    # --------------------------------------------------
    # LIVE EXECUTION (FUTURE CONTROLS)
    # --------------------------------------------------
    # margin / exposure / broker checks will live here

    return True
