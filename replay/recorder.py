from typing import List
from replay.schema import ReplayDecision

class ReplayRecorder:
    def __init__(self):
        self.decisions: List[ReplayDecision] = []

    def record(self, decision: ReplayDecision):
        self.decisions.append(decision)

    def summary(self):
        return {
            "total_steps": len(self.decisions),
            "approved": sum(1 for d in self.decisions if d.verdict == "APPROVE"),
            "blocked": sum(1 for d in self.decisions if d.verdict == "BLOCK"),
            "skipped": sum(1 for d in self.decisions if d.verdict == "SKIP"),
        }
