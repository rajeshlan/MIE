class DecisionTrace:
    def __init__(self):
        self.passed = []
        self.failed = []
        self.notes = []

    def pass_rule(self, rule: str):
        self.passed.append(rule)

    def fail_rule(self, rule: str, reason: str = None):
        self.failed.append(rule)
        if reason:
            self.notes.append(reason)

    def summary(self):
        return {
            "passed": self.passed,
            "failed": self.failed,
            "notes": self.notes
        }
