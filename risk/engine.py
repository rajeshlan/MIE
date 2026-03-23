# risk/engine.py

from collections import deque
from core.types import Verdict
from risk.position_sizing import RiskProfile
from explainability.decision_trace import DecisionTrace
from risk.grading import grade_setup
from attribution.trust_store import StrategyRegimeTrustStore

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

MAX_DAILY_LOSS_PCT = 0.03
MAX_CONSECUTIVE_LOSSES = 3


class RiskEngine:
    def __init__(
        self,
        account_balance=10_000,
        risk_per_trade=0.01,
        is_replay: bool = False,
    ):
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

        self.daily_pnl = 0.0
        self.consecutive_losses = 0
        self.system_paused = False

        mode = "REPLAY" if is_replay else "LIVE"
        self.trust_store = StrategyRegimeTrustStore.load(mode=mode)

    # --------------------------------------------------
    # SAFETY SNAPSHOT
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
    # CORE EVALUATION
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
        # TRUST-WEIGHTED CONFIDENCE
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

                confidence = max(0.05, min(confidence, 0.95))
                decision["confidence"] = round(confidence, 4)

        # --------------------------------------------------
        # GRADE SCALING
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

        # ✅ TRADE CONSTRUCTION
        decision = self._construct_trade(decision)

        self.last_approved_confidence = confidence
        self.last_approved_bar = decision.get("bar_index")

        return decision

    # --------------------------------------------------
    # UPDATE AFTER TRADE
    # --------------------------------------------------
    def update_after_trade(self, pnl: float):
        self.daily_pnl += pnl

        if pnl < 0:
            self.consecutive_losses += 1
        else:
            self.consecutive_losses = 0

    # --------------------------------------------------
    # TRADE CONSTRUCTION (PHASE-TRADE-1)
    # --------------------------------------------------
    def _construct_trade(self, decision: dict) -> dict:
        """
        Builds SL / TP / position sizing with DYNAMIC RISK SCALING
        and PORTFOLIO VOLATILITY GOVERNANCE.
        """
        entry = float(decision.get("price", 0))
        signal = decision.get("signal")

        if entry <= 0 or signal not in ["BUY", "SELL"]:
            return decision

        # ----------------------------------------
        # 1. Dynamic Risk Scaling (Drawdown Based)
        # ----------------------------------------
        base_risk = self.risk_profile.risk_per_trade
        equity = self.risk_profile.account_balance
        
        peak_equity = getattr(self.risk_profile, "peak_equity", equity)
        
        if equity > peak_equity:
            self.risk_profile.peak_equity = equity
            peak_equity = equity

        drawdown = (peak_equity - equity) / peak_equity if peak_equity > 0 else 0

        if drawdown > 0.15:
            risk_multiplier = 0.50
        elif drawdown > 0.10:
            risk_multiplier = 0.70
        elif drawdown > 0.05:
            risk_multiplier = 0.85
        else:
            risk_multiplier = 1.00

        # ----------------------------------------
        # 2. Portfolio Volatility Governor (🔥)
        # ----------------------------------------
        market_volatility = getattr(self.risk_profile, "market_volatility", 0.02)

        if market_volatility > 0.05:     # High Volatility
            volatility_multiplier = 0.5
        elif market_volatility > 0.03:   # Elevated Volatility
            volatility_multiplier = 0.7
        elif market_volatility < 0.01:   # Low Volatility
            volatility_multiplier = 1.2
        else:                            # Normal Volatility
            volatility_multiplier = 1.0

        # Apply both multipliers to the base risk
        current_risk_pct = base_risk * risk_multiplier * volatility_multiplier
        risk_amount = equity * current_risk_pct

        # ----------------------------------------
        # 📊 LOG VOLATILITY GOVERNANCE
        # ----------------------------------------
        print(f"📊 VOL GOV | vol={market_volatility:.4f} | risk_multiplier={risk_multiplier:.2f} | final_risk_pct={current_risk_pct*100:.2f}%")

        # ----------------------------------------
        # 3. Final Trade Sizing
        # ----------------------------------------
        stop_distance_pct = 0.01

        if signal == "BUY":
            stop_loss = entry * (1 - stop_distance_pct)
            take_profit = entry * (1 + (stop_distance_pct * 2))
        elif signal == "SELL":
            stop_loss = entry * (1 + stop_distance_pct)
            take_profit = entry * (1 - (stop_distance_pct * 2))
        else:
            return decision

        risk_per_unit = abs(entry - stop_loss)
        if risk_per_unit == 0:
            return decision

        position_size_units = risk_amount / risk_per_unit
        position_size_usd = position_size_units * entry

        decision.update({
            "entry_price": round(entry, 6),
            "stop_loss": round(stop_loss, 6),
            "take_profit": round(take_profit, 6),
            "risk_amount_usd": round(risk_amount, 2),
            "position_size_usd": round(position_size_usd, 2),
            "rr_ratio": 2.0,
            "applied_risk_pct": round(current_risk_pct * 100, 2),
            "drawdown_multiplier": risk_multiplier,
            "volatility_multiplier": volatility_multiplier,
        })

        return decision
