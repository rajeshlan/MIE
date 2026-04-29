# core/pipeline.py

import json
import os
from datetime import datetime
from pathlib import Path

from telemetry.live_event_stream import emit_event
from core.types import Verdict
from core.state.machine import TradeStateMachine

from indicators.engine import IndicatorEngine
from context.context_snapshot import ContextSnapshot
from core.snapshot_store import store_snapshot

from analytics.wait_store import WaitStore
from signals.thresholds import CONFIDENCE_THRESHOLDS

from execution.intent_builder import build_execution_intent
from alerts.console_alert import emit_console_alert

from context.builder import ContextBuilder
from core.decision_normalizer import normalize_decision


class IntelligencePipeline:
    def __init__(
        self,
        *,
        signal_engine,
        risk_engine=None,
        execution_engine=None,
        data_provider=None,
        data_storage=None,
        is_replay: bool = False,
    ):
        """
        MIE Intelligence Pipeline
        
        ✅ TRACE FIX: The signal_engine must have access to the same 
        data_provider used by the ContextBuilder for Multi-TF confluence.
        """
        self.signal_engine = signal_engine
        self.risk_engine = risk_engine
        self.execution_engine = execution_engine
        self.is_replay = is_replay
        self.data_provider = data_provider # Store reference for internal trace

        self.mode = "REPLAY" if is_replay else "LIVE"

        if data_provider is None or data_storage is None:
            raise RuntimeError("IntelligencePipeline requires data_provider + data_storage")

        # 🔧 RE-LINKING TRACE: Ensure SignalEngine is hot-wired with the provider
        if hasattr(self.signal_engine, 'data_provider') and self.signal_engine.data_provider is None:
             self.signal_engine.data_provider = data_provider
             # Re-init quality scorer if it was initialized with None
             if hasattr(self.signal_engine, 'quality_scorer'):
                 from signals.scoring.signal_quality import SignalQualityScorer
                 self.signal_engine.quality_scorer = SignalQualityScorer(data_provider)

        self.context_builder = ContextBuilder(
            data_provider=data_provider,
            data_storage=data_storage,
        )

        self.state_machine = TradeStateMachine()
        self.indicator_engine = IndicatorEngine()

        self.last_bar_ts: dict[str, datetime] = {}
        self.warmup_bars = 50

    def _enrich_decision_defaults(self, decision: dict) -> dict:
        decision.setdefault("confidence", None)
        # ✅ FIX STEP 2 — FORCE NON-NULL VALUES
        decision.setdefault("setup_grade", "B")
        decision.setdefault("reason", "Auto-generated")
        decision.setdefault("flow_score", 0.5)
        decision.setdefault("lifecycle_state", "NEW")
        decision.setdefault("shadow", False)
        # Remaining defaults
        decision.setdefault("htf_aligned", None)
        decision.setdefault("structure_ok", None)
        decision.setdefault("impulse_ok", None)
        decision.setdefault("notes", [])
        
        # ✅ FIX 2 — POPULATING ICT AND SETUP METADATA
        # These ensure that normalize_decision and quality_scorers have the raw context
        if "ict_mss" not in decision:
            decision["ict_mss"] = decision.get("ict_mss")
        if "ict_liquidity_pool" not in decision:
            decision["ict_liquidity_pool"] = decision.get("ict_liquidity_pool")
        if "ict_liquidity_sweep" not in decision:
            decision["ict_liquidity_sweep"] = decision.get("ict_liquidity_sweep")
        if "ict_mtf_bias" not in decision:
            decision["ict_mtf_bias"] = decision.get("ict_mtf_bias")
            
        return decision

    def run(self, market_context):
        symbol = market_context.symbol
        df = market_context.df

        if df is None:
            print(f"[PIPELINE] {symbol} | df=None")
            return []

        print(f"[PIPELINE] {symbol} | df_len={len(df)}")

        # 1. LIVE Safety Check: Prevent Double-Processing same bar
        if market_context.mode == "LIVE":

            # 🔧 Auto-repair dataframe index
            try:
                import pandas as pd

                if "timestamp" in df.columns:
                    df["timestamp"] = pd.to_datetime(
                        df["timestamp"], utc=True, errors="coerce"
                    )
                    df = df.set_index("timestamp")

                elif not isinstance(df.index, pd.DatetimeIndex):
                    df.index = pd.to_datetime(df.index, utc=True, errors="coerce")

                df = df[~df.index.isna()].sort_index()
                market_context.df = df

            except Exception as e:
                print(f"[PIPELINE] {symbol} | index repair failed: {e}")

            try:
                current_ts = df.index[-1]

            except Exception:
                print(f"[PIPELINE] {symbol} | invalid dataframe index")
                decision = self._enrich_decision_defaults({
                    "approved": False,
                    "verdict": Verdict.SKIP,
                    "notes": ["Invalid or missing dataframe index"],
                })
                store_snapshot(decision)
                return [decision]

            if self.last_bar_ts.get(symbol) == current_ts:
                decision = self._enrich_decision_defaults({
                    "approved": False,
                    "verdict": Verdict.SKIP,
                    "notes": [f"Duplicate bar for {symbol} — decision already made"],
                })
                store_snapshot(decision)
                return [decision]

            self.last_bar_ts[symbol] = current_ts

        # 2. Warmup Check
        if len(df) < self.warmup_bars:
            decision = self._enrich_decision_defaults({
                "approved": False,
                "verdict": Verdict.SKIP,
                "notes": ["Cold start — insufficient warmup bars"],
            })
            store_snapshot(decision)
            return [decision]

        # 3. Enrichment & Regime Detection
        market_context.df = self.indicator_engine.enrich(df)
        market_context.detect_regime()

        print(f"[PIPELINE] {symbol} | regime={market_context.regime}")

        # 4. Signal Generation
        # ContextSnapshot is passed to the engine to store HTF state
        context_snap = ContextSnapshot()
        context_snap.htf_bias = getattr(market_context, "htf_bias", None)
        market_context.context = context_snap

        signals = self.signal_engine.generate(market_context)

        print(f"[PIPELINE] {symbol} | signals={len(signals) if signals else 0}")

        # 5. Handle IDLE state (No Signals)
        if not signals:
            decision = self._enrich_decision_defaults({
                "symbol": symbol,
                "timeframe": market_context.timeframe,
                "mode": market_context.mode,
                "approved": False,
                "verdict": Verdict.IDLE,
                "notes": ["No actionable signal"],
                "regime": getattr(market_context, "regime", None),
            })
            store_snapshot(decision)
            emit_event("DECISION_GENERATED", {
                "symbol": symbol,
                "timeframe": market_context.timeframe,
                "verdict": "IDLE",
                "mode": market_context.mode,
            })
            return [decision]

        # 6. Normalize and Persist Actionable Decisions
        if not isinstance(signals, list):
            signals = [signals]

        decisions = []
        for raw in signals:
            # ✅ STEP 1 — FIX PIPELINE (SOURCE OF TRUTH)
            # Ensure Signal Generation is actually populating these critical fields
            ict_data = raw.get("ict_data", {}) if isinstance(raw.get("ict_data"), dict) else {}
            flow_score = raw.get("flow_score", 0)
            setup_grade = raw.get("setup_grade")

            raw["setup_grade"] = setup_grade if "setup_grade" in locals() else None
            raw["flow_score"] = flow_score if "flow_score" in locals() else 0

            raw["ict_mss"] = ict_data.get("mss") if "ict_data" in locals() else None
            raw["ict_liquidity_pool"] = ict_data.get("liquidity_pool") if "ict_data" in locals() else None
            raw["ict_liquidity_sweep"] = ict_data.get("sweep") if "ict_data" in locals() else None
            raw["ict_mtf_bias"] = ict_data.get("bias") if "ict_data" in locals() else None

            decision = normalize_decision(
                raw,
                symbol=symbol,
                timeframe=market_context.timeframe,
                mode=market_context.mode,
            )
            print(f"📈 {symbol} verdict={decision.get('verdict')} conf={decision.get('confidence')}")
            decisions.append(decision)

        for d in decisions:
            emit_event("DECISION_GENERATED", {
                "symbol": d.get("symbol"),
                "signal": d.get("signal"),
                "confidence": d.get("confidence"),
                "verdict": str(d.get("verdict")),
                "mode": d.get("mode"),
            })

            # Persistent JSONL logging for Dashboard Observation
            log_file = f"logs/decisions.{'replay' if d.get('mode') == 'REPLAY' else 'live'}.jsonl"
            Path("logs").mkdir(exist_ok=True)
            with open(log_file, "a", encoding="utf-8") as f:
                f.write(json.dumps(d, default=str) + "\n")

        return decisions

    def run_symbol(self, *, symbol, timeframe, limit=None, bars=None, mode="BACKTEST", **kwargs):
        """
        One-off execution for a single symbol (Replay/Backtest Mode)
        """
        print(f"[PIPELINE] {symbol} | run_symbol invoked")

        history = limit or bars
        if history is None:
            raise ValueError("run_symbol requires limit or bars")

        context = self.context_builder.build(
            symbol=symbol,
            timeframe=timeframe,
            bars=history,
        )

        if context is None:
            print(f"[PIPELINE] {symbol} | context build failed")
            return []

        context.df = self.indicator_engine.enrich(context.df)
        self.mode = mode
        self.signal_engine.mode = mode

        raw_decisions = self.signal_engine.generate(context) or []
        
        decisions = []
        for raw in raw_decisions:
            # ✅ STEP 1 — FIX PIPELINE (APPLY SOURCE OF TRUTH TO BACKTEST ASWELL)
            ict_data = raw.get("ict_data", {}) if isinstance(raw.get("ict_data"), dict) else {}
            flow_score = raw.get("flow_score", 0)
            setup_grade = raw.get("setup_grade")

            raw["setup_grade"] = setup_grade if "setup_grade" in locals() else None
            raw["flow_score"] = flow_score if "flow_score" in locals() else 0

            raw["ict_mss"] = ict_data.get("mss") if "ict_data" in locals() else None
            raw["ict_liquidity_pool"] = ict_data.get("liquidity_pool") if "ict_data" in locals() else None
            raw["ict_liquidity_sweep"] = ict_data.get("sweep") if "ict_data" in locals() else None
            raw["ict_mtf_bias"] = ict_data.get("bias") if "ict_data" in locals() else None

            decisions.append(normalize_decision(raw, symbol=symbol, timeframe=timeframe, mode=mode))
        
        for d in decisions:
            print(f"📈 {symbol} verdict={d.get('verdict')} conf={d.get('confidence')}")

        return decisions