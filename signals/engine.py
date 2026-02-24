# signals/engine.py

DEBUG_SIGNAL_INTROSPECTION = True

import os
from collections import defaultdict

from telemetry.signal_metrics import SignalTelemetry
from telemetry.signal_distribution import log_signal_distribution
from analytics.strategy_ledger import log_strategy_decision

telemetry = SignalTelemetry()

# --------------------------------------------------
# 🧪 PHASE-42.4 — NEAR MISS TEST MODE (REPLAY ONLY)
# --------------------------------------------------
NEAR_MISS_TEST_MODE = os.getenv("NEAR_MISS_TEST") == "1"

# --------------------------------------------------
# 🧠 TRUST CONSTANTS
# --------------------------------------------------
HARD_BLOCK_TRUST = 0.15
SOFT_BLOCK_TRUST = 0.35
SOFT_CONF_MULTIPLIER = 0.6


def regime_confidence(regime):
    return {
        "TRENDING": 1.0,
        "RANGING": 0.7,
        "DEAD": 0.3,
    }.get(str(regime), 0.5)


# --------------------------------------------------
# STRATEGIES
# --------------------------------------------------
from signals.strategies.sma_macd import evaluate as sma_macd_strategy
from signals.strategies.rsi_range import evaluate as rsi_range

# --------------------------------------------------
# INDICATORS / REGIME
# --------------------------------------------------
from indicators.macd import apply_macd
from indicators.regime import detect_market_regime

# --------------------------------------------------
# RISK / MEMORY
# --------------------------------------------------
from signals.memory import SignalMemory
from risk.position_sizer import calculate_position_size

# --------------------------------------------------
# 🧠 STRATEGY × REGIME BIAS
# --------------------------------------------------
from attribution.strategy_regime_bias_store import StrategyRegimeBiasStore

# --------------------------------------------------
# 🧠 NEAR MISS + WAIT
# --------------------------------------------------
from analytics.near_miss_store import log_near_miss
from core.wait_store import WaitStore


class SignalEngine:
    MIN_BARS = 50
    MIN_POSITION_SIZE = 0.15

    def __init__(self):
        self.signal_memory = SignalMemory()
        self._last_bar_index = None
        self.trust_store = None
        self.mode = None
        self.calibration_stats = defaultdict(int)

    # ==================================================
    # 🧠 REGIME-AWARE SIGNAL GENERATION
    # ==================================================
    def generate(self, context):

        symbol = context.symbol
        df = context.df
        timeframe = context.timeframe

        # 🔥 STEP 5 — SIGNAL ENTRY LOG
        print(f"[SIGNAL] Evaluating {symbol}")

        wait_store = WaitStore(mode=self.mode)

        if df is None or len(df) < self.MIN_BARS:
            print(f"[SIGNAL] {symbol} | generated=0")
            return []

        df = apply_macd(df.copy())
        regime = detect_market_regime(df)
        context.regime = regime

        print(f"🧠 REGIME DEBUG | {symbol} | {regime.name}")

        if regime is None:
            print(f"[SIGNAL] {symbol} | generated=0")
            return []

        decisions = []

        # ==================================================
        # 📉 RANGING REGIME → RSI ONLY
        # ==================================================
        if regime.name == "RANGING":

            print(f"📊 RSI DEBUG | {symbol} | RSI={round(df['RSI'].iloc[-1],2)}")

            rsi_signal = rsi_range(df)

            if rsi_signal:
                confidence = float(rsi_signal.get("confidence", 0.55))
                position_size = calculate_position_size(confidence, regime)

                if position_size >= self.MIN_POSITION_SIZE:
                    decisions.append({
                        "symbol": symbol,
                        "timeframe": timeframe,
                        "signal": rsi_signal.get("signal"),
                        "strategy": "RSI_RANGE",
                        "confidence": confidence,
                        "verdict": "APPROVE",
                        "regime": regime,
                        "position_size": position_size,
                        "price": float(df["close"].iloc[-1]),
                        "setup_grade": "B",
                        "trust_score": None,
                        "trust_action": "NONE",
                        "trust_reason": None,
                    })

        # ==================================================
        # 📈 TRENDING / DEAD → SMA_MACD ONLY
        # ==================================================
        elif regime.name in ("TRENDING", "DEAD"):

            raw = sma_macd_strategy(df, context=context)

            if raw:
                strength = raw.get("strength", "weak")

                confidence = {
                    "weak": 0.30,
                    "medium": 0.60,
                    "moderate": 0.60,
                    "strong": 1.00,
                }.get(strength, 0.30)

                confidence = min(round(confidence, 2), 0.90)

                position_size = calculate_position_size(confidence, regime)

                if position_size >= self.MIN_POSITION_SIZE:
                    decisions.append({
                        "symbol": symbol,
                        "timeframe": timeframe,
                        "signal": raw.get("signal"),
                        "strategy": "SMA_MACD",
                        "confidence": confidence,
                        "verdict": "APPROVE",
                        "regime": regime,
                        "position_size": position_size,
                        "price": float(df["close"].iloc[-1]),
                        "setup_grade": raw.get("grade"),
                        "trust_score": None,
                        "trust_action": "NONE",
                        "trust_reason": None,
                    })

        # ==================================================
        # 🧠 TRUST GATE
        # ==================================================
        final_decisions = []

        for d in decisions:
            strategy = d["strategy"]
            reg = str(d["regime"])

            trust = None
            if self.trust_store:
                trust = self.trust_store.get_trust(strategy, reg) or 0.0
                d["trust_score"] = trust

            if trust is not None and trust < HARD_BLOCK_TRUST:
                continue

            if trust is not None and trust < SOFT_BLOCK_TRUST:
                d["confidence"] = round(
                    d["confidence"] * SOFT_CONF_MULTIPLIER,
                    3
                )
                d["trust_action"] = "SOFT_SUPPRESS"

            final_decisions.append(d)

            if self.trust_store and self.trust_store.in_recovery:
                expectancy = d.get("confidence", 0.0)
                self.trust_store.update_recovery_score(
                    signal_quality=expectancy * regime_confidence(reg)
                )

        # 🔥 STEP 5 — SIGNAL EXIT LOG
        print(f"[SIGNAL] {symbol} | generated={len(final_decisions)}")

        return final_decisions