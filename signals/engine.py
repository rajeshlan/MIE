# signals/engine.py

import os
from collections import defaultdict
from datetime import datetime, timezone

from telemetry.signal_metrics import SignalTelemetry
from telemetry.signal_distribution import log_signal_distribution
from analytics.strategy_ledger import log_strategy_decision

# --------------------------------------------------
# 🧪 PHASE-42.4 — NEAR MISS TEST MODE (REPLAY ONLY)
# --------------------------------------------------
NEAR_MISS_TEST_MODE = os.getenv("NEAR_MISS_TEST") == "1"

# --------------------------------------------------
# 🧪 DEBUG_FORCE — synthetic BUY for pipeline / Telegram tests
# LIVE uses real strategies unless MIE_DEBUG_FORCE=1
# --------------------------------------------------
def _debug_force_enabled(context) -> bool:
    """
    - MIE_DEBUG_FORCE=1|true|yes → force on (any mode)
    - MIE_DEBUG_FORCE=0|false|no → force off (any mode)
    - unset → on only for REPLAY (paper / single-run), off for LIVE / SCAN
    """
    raw = os.getenv("MIE_DEBUG_FORCE", "").strip().lower()
    if raw in ("1", "true", "yes", "on"):
        return True
    if raw in ("0", "false", "no", "off"):
        return False
    return getattr(context, "mode", None) == "REPLAY"

# --------------------------------------------------
# 🧠 TRUST CONSTANTS
# --------------------------------------------------
HARD_BLOCK_TRUST = 0.15
SOFT_BLOCK_TRUST = 0.35
SOFT_CONF_MULTIPLIER = 0.6

# --------------------------------------------------
# STRATEGIES & INDICATORS
# --------------------------------------------------
from signals.strategies.sma_macd import evaluate as sma_macd_strategy
from indicators.macd import apply_macd
from indicators.regime import detect_market_regime

# --------------------------------------------------
# RISK / MEMORY / ANALYTICS
# --------------------------------------------------
from signals.memory import SignalMemory
from risk.position_sizer import calculate_position_size
from analytics.near_miss_store import log_near_miss
from core.wait_store import WaitStore

telemetry = SignalTelemetry()

class SignalEngine:
    MIN_BARS = 50
    MIN_POSITION_SIZE = 0.15
    MAX_TRADES_PER_CYCLE = 2  # 🎯 Prevents mass entry during volatility

    def __init__(self, trust_store=None):
        self.signal_memory = SignalMemory()
        self._last_bar_index = None
        self.trust_store = trust_store
        self.mode = None
        self.calibration_stats = defaultdict(int)

    def generate(self, context):
        """
        Generates regime-aware signals with built-in trust filtering and safety fallback.
        """
        symbol = context.symbol
        df = context.df
        timeframe = context.timeframe

        if df is None or len(df) < self.MIN_BARS:
            return []

        # 1. Indicator & Regime Detection
        df = apply_macd(df.copy())
        regime = detect_market_regime(df)
        context.regime = regime

        if regime is None:
            return []

        print(f"🧠 {symbol} | regime={regime.name}")

        row = df.iloc[-1]
        prev_row = df.iloc[-2]
        last_close = float(row["close"])

        # 2. Strategy routing — DEBUG_FORCE only in REPLAY (or MIE_DEBUG_FORCE=1)
        raw_decisions = []

        if _debug_force_enabled(context):
            sig = {"signal": "BUY", "confidence": 0.6}
            raw_decisions.append({**sig, "strategy": "DEBUG_FORCE"})
            print(f"🧪 RAW DECISION → {raw_decisions}")
        else:
            # LIVE / SCAN / REPLAY with MIE_DEBUG_FORCE=0: real strategies
            sm = sma_macd_strategy(df, context)
            if sm:
                grade = sm.get("grade", "C")
                conf_map = {"A": 0.72, "B": 0.62, "C": 0.52}
                conf = conf_map.get(grade, 0.55)
                raw_decisions.append({
                    **sm,
                    "confidence": conf,
                    "strategy": "SMA_MACD",
                })
            if raw_decisions:
                print(f"📈 RAW DECISION → {raw_decisions}")
            else:
                print(f"ℹ️ {symbol} | no SMA_MACD signal (live path)")

        if raw_decisions:
            print(
                f"🧪 RAW SIGNALS {symbol}: {len(raw_decisions)} | "
                f"Strategy: {[d.get('strategy') for d in raw_decisions]}"
            )

        # 3. Regime-Adaptive Filtering & Hydration
        filtered_decisions = []
        
        for d in raw_decisions:
            sig_type = d.get("signal")
            
            # --- 🔥 Confirmation logic (Price action direction) ---
            is_confirmed = True
            if regime.name == "TRENDING":
                # Ensure current candle isn't moving against the signal direction
                if sig_type in ["BUY", "LONG"] and last_close < (prev_row["close"] * 0.999):
                    is_confirmed = False
                elif sig_type in ["SELL", "SHORT"] and last_close > (prev_row["close"] * 1.001):
                    is_confirmed = False

            if not is_confirmed:
                continue

            # --- Sizing & Meta-data Hydration ---
            confidence = float(d.get("confidence", 0.50))
            strategy_name = d["strategy"]
            
            # 🔌 Check Trust Store for this strategy/regime combo
            regime_key = regime.name if hasattr(regime, "name") else str(regime)
            trust = self.trust_store.get_trust(strategy_name, regime_key) if self.trust_store else 1.0
            if trust is None:
                # Unknown strategy/regime trust should be neutral, not fatal.
                trust = 1.0
            
            # Circuit Breaker: Reject if strategy is currently failing hard
            if trust < HARD_BLOCK_TRUST:
                continue
            
            # Soft Adjustment: Lower confidence if trust is shaky
            if trust < SOFT_BLOCK_TRUST:
                confidence *= SOFT_CONF_MULTIPLIER

            # Finalize Decision Object
            setup_grade = d.get("grade") or d.get("setup_grade")
            notes = d.get("notes", [])
            reason = ", ".join(notes) if isinstance(notes, list) and notes else f"{d.get('strategy', '')} {regime.name}"
            d.update({
                "symbol": symbol,
                "timeframe": timeframe,
                "regime": regime.name,
                "price": last_close,
                "confidence": round(confidence, 4),
                "position_size": calculate_position_size(confidence, regime),
                "verdict": "APPROVE",
                "setup_grade": setup_grade,
                "reason": reason,
                "lifecycle_state": "VALIDATING",
                "lifecycle_trace": ["WAITING", "VALIDATING"],
                "ts": datetime.now(timezone.utc).isoformat()
            })

            # Gate: Min size check — FIX 4: TEMP bypass (always append)
            filtered_decisions.append(d)

        # --------------------------------------------------
        # ⚖️ ✅ FIX 1: RELAXED SIGNAL FALLBACK
        # --------------------------------------------------
        if not filtered_decisions and raw_decisions:
            best_raw = max(raw_decisions, key=lambda x: x.get("confidence", 0))
            raw_conf = best_raw.get("confidence", 0)

            # Rescue if confidence > 55%
            if raw_conf >= 0.55:
                print(f"⚖️ RESCUE: Bypassing strict filters for {symbol} | Raw Conf: {raw_conf}")
                best_raw.update({
                    "symbol": symbol,
                    "timeframe": timeframe,
                    "regime": regime.name,
                    "price": last_close,
                    "confidence": round(raw_conf * 0.7, 4), # 30% confirmation penalty
                    "position_size": self.MIN_POSITION_SIZE,
                    "verdict": "APPROVE",
                    "ts": datetime.now(timezone.utc).isoformat()
                })
                filtered_decisions = [best_raw]

        # 4. Final Sort & Limit
        final_decisions = sorted(filtered_decisions, key=lambda x: x["confidence"], reverse=True)
        final_decisions = final_decisions[:self.MAX_TRADES_PER_CYCLE]

        return final_decisions
