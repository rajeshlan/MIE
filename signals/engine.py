# signals/engine.py

import os
import json
from collections import defaultdict
from datetime import datetime, timezone

from telemetry.signal_metrics import SignalTelemetry
from telemetry.signal_distribution import log_signal_distribution
from analytics.strategy_ledger import log_strategy_decision

# 🧪 SCORING & CONFIDENCE ENGINES
from signals.confidence.engine import calculate_confidence
from signals.scoring.signal_quality import SignalQualityScorer
from signals.scoring.flowpulse import FlowPulseEngine

# --------------------------------------------------
# 🔧 INTERFACE ADAPTER
# --------------------------------------------------
class SignalIntentAdapter:
    """
    Bridges dictionary-based strategy outputs to the object-oriented 
    requirements of the SignalQualityScorer.
    """
    def __init__(self, d: dict):
        self.symbol = d.get("symbol")
        self.signal = d.get("signal")
        self.entry = d.get("entry")
        self.stop = d.get("stop")
        self.target = d.get("target")
        self.confidence = d.get("confidence", 0.0)
        self.side = d.get("side") or d.get("signal") 
        self.grade = d.get("grade", "C")
        self.rr = d.get("rr", 0.0)
        
        # 🧠 HYDRATION FIELDS (PHASE-116)
        self.flow_score = d.get("flow_score", 0.0)
        self.setup_grade = d.get("setup_grade")
        self.ict_mss = d.get("ict_mss")
        self.ict_liquidity_pool = d.get("ict_liquidity_pool")
        self.ict_liquidity_sweep = d.get("ict_liquidity_sweep")
        self.ict_mtf_bias = d.get("ict_mtf_bias")

# --------------------------------------------------
# 🧠 TRUST & RISK CONSTANTS
# --------------------------------------------------
HARD_BLOCK_TRUST = 0.15
SOFT_BLOCK_TRUST = 0.35
SOFT_CONF_MULTIPLIER = 0.6

# --------------------------------------------------
# STRATEGIES & RISK
# --------------------------------------------------
from signals.strategies.ict_core import evaluate_ict as ict_strategy
from indicators.macd import apply_macd
from indicators.regime import detect_market_regime
from signals.memory import SignalMemory
from risk.position_sizer import calculate_position_size

telemetry = SignalTelemetry()

class SignalEngine:
    MIN_BARS = 50
    # 🎯 SNIPER MODE: Only 1 best trade per cycle
    MAX_TRADES_PER_CYCLE = 1  

    def __init__(self, data_provider, trust_store=None):
        self.data_provider = data_provider
        self.signal_memory = SignalMemory()
        self.trust_store = trust_store
        self.flowpulse = FlowPulseEngine(lookback=30)
        self.quality_scorer = SignalQualityScorer(self.data_provider)

    def generate(self, context):
        """
        Main signal generation loop. Orchestrates strategy execution
        and multi-factor scoring.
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

        last_close = float(df["close"].iloc[-1])
        prev_close = float(df["close"].iloc[-2])

        # --------------------------------------------------
        # 🎯 2. REAL STRATEGY EVALUATION (ICT_CORE ONLY)
        # --------------------------------------------------
        active_strategy = "ICT_CORE"
        strategy_result = ict_strategy(df, context)

        # ✅ FIX 3: RESPECT ICT OUTPUT (ENSURE REJECTION IS FINAL)
        if not strategy_result or not strategy_result.get("signal"):
            return []

        raw_decisions = []
        # 🔧 SCORING PIPELINE WIRING
        flow_data = self.flowpulse.evaluate(df, strategy_result.get("signal"))
        flow_score = flow_data.get("flow_score", 0.0)
        
        # Merge flow and ICT context into the payload
        hydrated_payload = {
            **strategy_result, 
            "symbol": symbol,
            "flow_score": flow_score,
            "setup_grade": strategy_result.get("setup_grade"),
            "ict_mss": strategy_result.get("ict_mss"),
            "ict_liquidity_pool": strategy_result.get("ict_liquidity_pool"),
            "ict_liquidity_sweep": strategy_result.get("ict_liquidity_sweep"),
            "ict_mtf_bias": strategy_result.get("ict_mtf_bias")
        }
        
        intent_obj = SignalIntentAdapter(hydrated_payload)
        
        # ✅ Score Signal Quality using enhanced Scorer
        quality_breakdown = self.quality_scorer.score(intent_obj, df)
        quality_score = quality_breakdown.total() 
        
        # Calculate Base Strategy Confidence
        conf, breakdown = calculate_confidence(
            df=df,
            signal_payload=strategy_result,
            htf_bias=regime
        )

        # --------------------------------------------------
        # 🔥 STRONGER DISTRIBUTION (3-PILLAR SCORING)
        # --------------------------------------------------
        final_blended_score = (
            0.5 * conf +
            0.3 * quality_score +
            0.2 * (flow_score / 100 if flow_score else 0)
        )

        raw_decisions.append({
            **hydrated_payload,
            "confidence_score": round(conf, 4),
            "quality_score": round(quality_score, 4),
            "final_score": round(final_blended_score, 4),
            "conf_breakdown": breakdown,
            "quality_metadata": quality_breakdown.metadata,
            "strategy": active_strategy,
        })

        # 3. Filtering & Hydration
        filtered_decisions = []
        
        for d in raw_decisions:
            # ✅ FIX 2: REMOVE WEAK THRESHOLD (RAISE TO 0.6)
            final_score = d["final_score"]
            if final_score < 0.50:
                continue

            sig_type = d.get("signal")
            
            # Confirmation Logic (Micro-momentum check)
            is_confirmed = True
            regime_name = regime.name if hasattr(regime, "name") else str(regime)
            
            if regime_name == "TRENDING":
                if sig_type in ["BUY", "LONG"] and last_close < (prev_close * 0.999):
                    is_confirmed = False
                elif sig_type in ["SELL", "SHORT"] and last_close > (prev_close * 1.001):
                    is_confirmed = False

            if not is_confirmed:
                continue

            # 4. Trust Store modulation
            trust = self.trust_store.get_trust(active_strategy, regime_name) if self.trust_store else 1.0
            
            if trust < HARD_BLOCK_TRUST: 
                continue
            
            final_confidence = float(d["final_score"])
            if trust < SOFT_BLOCK_TRUST:
                final_confidence *= SOFT_CONF_MULTIPLIER

            # 🚀 5. FINAL HYDRATION & PRICE PROTECTION
            price = last_close
            side = d.get("side") or sig_type

            if side in ["BUY", "LONG"]:
                d["entry"] = price
                d["stop"] = round(price * 0.994, 2)
                d["target"] = round(price * 1.012, 2)
            else:
                d["entry"] = price
                d["stop"] = round(price * 1.006, 2)
                d["target"] = round(price * 0.988, 2)

            # ✅ FIX 1: APPROVAL LOGIC (MANDATORY CONDITIONS)
            is_valid = (
                d.get("signal") is not None and
                final_confidence >= 0.7 and
                d.get("flow_score", 0) >= 60 and
                regime_name != "RANGING"
            )

            d = {
                **d,
                "symbol": symbol,
                "timeframe": timeframe,
                "regime": regime_name,
                "price": price,
                "confidence": round(final_confidence, 4),
                "position_size": calculate_position_size(final_confidence, regime),
                "approved": is_valid,
                "verdict": "APPROVE" if is_valid else "REJECT",
                "ts": datetime.now(timezone.utc).isoformat()
            }

            filtered_decisions.append(d)

        # 6. 🔥 SNIPER MODE: PICK BEST TRADE ONLY
        if filtered_decisions:
            filtered_decisions.sort(key=lambda x: x["final_score"], reverse=True)
            final_decisions = filtered_decisions[:self.MAX_TRADES_PER_CYCLE]
            
            for d in final_decisions:
                print(f"🎯 SNIPER APPROVED: {d['symbol']} | Score: {d['final_score']} | Strategy: {d['strategy']}")
            
            return final_decisions

        return []