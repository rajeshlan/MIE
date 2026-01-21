# execution/engine.py


class ExecutionEngine:
    def __init__(self, enabled: bool = False):
        self.enabled = enabled

    def execute(self, decision: dict, context=None):
        # 🔒 ABSOLUTE SAFETY — NEVER EXECUTE IN REPLAY
        if context and context.mode != "LIVE":
            return None

        # 🔒 GLOBAL EXECUTION SWITCH
        if not self.enabled:
            return None

        # 🔒 APPROVAL GATE
        if decision.get("approved") is not True:
            return None

        side = decision.get("signal")
        price = decision.get("entry")

        print(f"🚀 LIVE EXECUTION | {side} @ {price}")
