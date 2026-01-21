# execution/intent_builder.py

from dataclasses import dataclass
from typing import Optional
from datetime import datetime


# ==================================================
# 🔒 LIVE SYMBOL WHITELIST
# ==================================================
LIVE_SYMBOL_WHITELIST = {"BTCUSDT"}


@dataclass
class ExecutionIntent:
    symbol: str
    timeframe: str
    strategy: str
    signal: str           # BUY / SELL
    position: str         # LONG / SHORT

    entry: float
    stop: float
    target: float
    rr: float

    confidence: float
    regime: str
    mode: str

    created_at: str

    def is_valid(self) -> bool:
        if self.position == "LONG":
            return self.stop < self.entry < self.target
        if self.position == "SHORT":
            return self.target < self.entry < self.stop
        return False

    def to_dict(self) -> dict:
        return self.__dict__.copy()


# ==================================================
# 🧠 INTENT BUILDER — PHASE-101 SAFE
# ==================================================
def build_execution_intent(
    decision: dict,
    mode: str,
) -> Optional[ExecutionIntent]:

    # --------------------------------------------------
    # 🚫 HARD BLOCK — RECOVERY MODE
    # --------------------------------------------------
    if mode in ("RECOVERY",) or decision.get("in_recovery"):
        return None

    # --------------------------------------------------
    # 🚫 LIVE SYMBOL WHITELIST
    # --------------------------------------------------
    if mode == "LIVE":
        symbol = decision.get("symbol")
        if symbol not in LIVE_SYMBOL_WHITELIST:
            return None

    # --------------------------------------------------
    # FORCE TEST BYPASS
    # --------------------------------------------------
    if decision.get("strategy") == "FORCED_TEST":
        decision["strategy"] = "SMA_MACD"

    signal = decision.get("signal")
    if signal not in ("BUY", "SELL"):
        return None

    position = "LONG" if signal == "BUY" else "SHORT"

    entry = decision.get("entry")
    stop = decision.get("stop")
    target = decision.get("target")

    if not all([entry, stop, target]):
        return None

    if position == "LONG" and not (stop < entry < target):
        return None

    if position == "SHORT" and not (target < entry < stop):
        return None

    if position == "LONG":
        risk = entry - stop
        reward = target - entry
    else:
        risk = stop - entry
        reward = entry - target

    if risk <= 0:
        return None

    rr = round(reward / risk, 2)
    if rr <= 0:
        return None

    intent = ExecutionIntent(
        symbol=decision["symbol"],
        timeframe=decision["timeframe"],
        strategy=decision["strategy"],
        signal=signal,
        position=position,
        entry=round(entry, 2),
        stop=round(stop, 2),
        target=round(target, 2),
        rr=rr,
        confidence=decision.get("confidence", 0.0),
        regime=str(decision.get("regime")),
        mode=mode,
        created_at=datetime.utcnow().isoformat(),
    )

    # --------------------------------------------------
    # EXPLAINABILITY (NON-EXECUTIONAL)
    # --------------------------------------------------
    intent.explain = {
        "strategy": decision.get("strategy"),
        "regime": decision.get("regime"),
        "trust": decision.get("trust_score"),
        "expectancy": decision.get("expectancy"),
        "risk_reward": rr,
    }

    return intent
