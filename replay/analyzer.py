#replay/analyzer.py

from collections import Counter
from core.types import Verdict


class ReplayAnalyzer:
    def __init__(self):
        self.total_steps = 0
        self.approved = 0
        self.blocked = 0
        self.skipped = 0

        self.regime_distribution = {}
        self.block_reasons = Counter()
        self.skip_reasons = Counter()
        self.grade_counter = Counter()

        self.confidence_approved = []
        self.confidence_blocked = []

        # 🛑 PHASE-23 — SAFETY EVENTS
        self.safety_events = {
            "paused": 0,
            "daily_loss_hit": 0,
            "consecutive_loss_hit": 0
        }

        print("🔥 ReplayAnalyzer INIT 🔥")

    def record(self, decision: dict):
        self.total_steps += 1

        verdict = decision.get("verdict")
        notes = decision.get("notes", [])
        grade = decision.get("setup_grade")
        conf = decision.get("confidence")

        # 🛑 SAFETY TRACKING
        safety = decision.get("safety", {})
        if safety.get("system_paused"):
            self.safety_events["paused"] += 1

        for n in notes:
            if "Daily loss" in n:
                self.safety_events["daily_loss_hit"] += 1
            if "consecutive" in n.lower():
                self.safety_events["consecutive_loss_hit"] += 1

        if decision.get("approved"):
            self.approved += 1
            if conf is not None:
                self.confidence_approved.append(conf)

        elif verdict == Verdict.BLOCK:
            self.blocked += 1
            for n in notes:
                self.block_reasons[n] += 1
            if conf is not None:
                self.confidence_blocked.append(conf)

        else:
            self.skipped += 1
            for n in notes:
                self.skip_reasons[n] += 1

        if grade:
            self.grade_counter[grade] += 1

    def summary(self):
        print("\n🛑 SAFETY SUMMARY")
        print(self.safety_events)

        return {
            "total_steps": self.total_steps,
            "approved": self.approved,
            "blocked": self.blocked,
            "skipped": self.skipped,
            "block_reasons": dict(self.block_reasons),
            "skip_reasons": dict(self.skip_reasons),
            "setup_grades": dict(self.grade_counter),
            "confidence_histogram": {
                "approved": {
                    "min": min(self.confidence_approved) if self.confidence_approved else None,
                    "max": max(self.confidence_approved) if self.confidence_approved else None,
                    "count": len(self.confidence_approved),
                },
                "blocked": {
                    "min": min(self.confidence_blocked) if self.confidence_blocked else None,
                    "max": max(self.confidence_blocked) if self.confidence_blocked else None,
                    "count": len(self.confidence_blocked),
                },
            },
            "safety_events": self.safety_events,
        }
