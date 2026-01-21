#risk/engine.py

from collections import deque

from core.types import Verdict
from risk.position_sizing import RiskProfile

from explainability.decision_trace import DecisionTrace
from risk.grading import grade_setup

# --------------------------------------------------
# 🧠 PHASE-30 — TRUST STORE (READ-ONLY)
# --------------------------------------------------
from attribution.trust_store import StrategyRegimeTrustStore


# --------------------------------------------------
# 🧠 CONFIDENCE & GRADE CONTROLS
# --------------------------------------------------
GRADE_CONFIDENCE_FLOORS = {
    "A": 0.40,
    "B": 0.50,
    "C": 0.65,
    "F": 1.00,
}

GRADE_CONFIDENCE_MULTIPLIER = {
    "A": 1.10,
    "B": 1.00,
    "C": 0.85,
    "F": 0.70,
}

MIN_FLOOR_FACTOR = 0.85
MAX_ADJUSTMENT = 0.15

LOSS_COOLDOWN_BARS = 5

# --------------------------------------------------
# 🛑 HARD SAFETY LIMITS
# --------------------------------------------------
MAX_DAILY_LOSS_PCT = 0.03
MAX_CONSECUTIVE_LOSSES = 3
# --------------------------------------------------


class RiskEngine:
    def __init__(
        self,
        account_balance=10_000,
        risk_per_trade=0.01,
        is_replay: bool = False,
    ):
        # 🔥 MODE AWARENESS
        self.is_replay = is_replay

        self.risk_profile = RiskProfile(
            account_balance=account_balance,
            risk_per_trade=risk_per_trade,
        )

        self.last_approved_bar = None
        self.last_approved_confidence = None

        self.loss_memory = {
            "active": False,
            "bars_since_loss": 0,
        }

        self.recent_results = deque(maxlen=5)

        # 🔐 SAFETY STATE
        self.daily_pnl = 0.0
        self.consecutive_losses = 0
        self.system_paused = False

        # --------------------------------------------------
        # 🧠 TRUST STORE — HARD MODE SEPARATION
        # --------------------------------------------------
        mode = "REPLAY" if is_replay else "LIVE"
        self.trust_store = StrategyRegimeTrustStore.load(mode=mode)

    # --------------------------------------------------
    # 🛑 SAFETY SNAPSHOT
    # --------------------------------------------------
    def safety_snapshot(self):
        return {
            "system_paused": self.system_paused,
            "daily_pnl": round(self.daily_pnl, 2),
            "consecutive_losses": self.consecutive_losses,
        }

    def safety_check(self):
        if self.system_paused:
            return False, "System paused"

        if self.daily_pnl <= -self.risk_profile.account_balance * MAX_DAILY_LOSS_PCT:
            self.system_paused = True
            return False, "Daily loss limit breached"

        if self.consecutive_losses >= MAX_CONSECUTIVE_LOSSES:
            self.system_paused = True
            return False, "Max consecutive losses reached"

        return True, None

    # --------------------------------------------------
    # 🧠 CORE EVALUATION
    # --------------------------------------------------
    def evaluate(self, decision: dict, account_state=None) -> dict:
        trace = DecisionTrace()

        allowed, reason = self.safety_check()
        if not allowed:
            decision.update({
                "approved": False,
                "verdict": Verdict.BLOCK,
                "notes": [f"SAFETY: {reason}"],
                "safety": self.safety_snapshot(),
            })
            return decision

        if decision.get("signal") is None:
            decision.update({
                "approved": False,
                "verdict": Verdict.SKIP,
                "notes": ["No signal generated"],
                "safety": self.safety_snapshot(),
            })
            return decision

        decision["setup_grade"] = grade_setup(decision)
        grade = decision["setup_grade"]

        raw_conf = decision.get("confidence", 0.0)
        confidence = raw_conf

        # --------------------------------------------------
        # 🧠 PHASE-32 — TRUST-WEIGHTED CONFIDENCE
        # --------------------------------------------------
        if (
            hasattr(self, "trust_store")
            and decision.get("strategy")
            and decision.get("regime")
        ):
            trust = self.trust_store.get_trust(
                decision["strategy"],
                decision["regime"],
            )

            if trust is not None:
                if trust < 0.30:
                    confidence *= 0.85
                elif trust > 0.55:
                    confidence *= 1.10

                # Hard safety clamps
                confidence = max(0.05, min(confidence, 0.95))
                decision["confidence"] = round(confidence, 4)

        # --------------------------------------------------
        # 🎓 GRADE SCALING (EXISTING LOGIC)
        # --------------------------------------------------
        confidence = min(
            confidence * GRADE_CONFIDENCE_MULTIPLIER.get(grade, 1.0),
            1.0,
        )

        decision["confidence"] = round(confidence, 4)

        base_floor = GRADE_CONFIDENCE_FLOORS[grade]
        required_conf = max(
            base_floor - MAX_ADJUSTMENT,
            base_floor * MIN_FLOOR_FACTOR,
        )

        if confidence < required_conf:
            decision.update({
                "approved": False,
                "verdict": Verdict.BLOCK,
                "notes": [f"Grade {grade} requires ≥ {required_conf:.2f}"],
                "safety": self.safety_snapshot(),
            })
            return decision

        decision.update({
            "approved": True,
            "verdict": Verdict.APPROVE,
            "safety": self.safety_snapshot(),
        })

        self.last_approved_confidence = confidence
        self.last_approved_bar = decision.get("bar_index")

        return decision

    # --------------------------------------------------
    # 🔄 UPDATE AFTER TRADE
    # --------------------------------------------------
    def update_after_trade(self, pnl: float):
        self.daily_pnl += pnl

        if pnl < 0:
            self.consecutive_losses += 1
        else:
            self.consecutive_losses = 0
